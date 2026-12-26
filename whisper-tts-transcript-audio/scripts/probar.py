#!/usr/bin/env python3
"""Pruebas aisladas de reanudación, reparación e integridad; no cargan modelos."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

from desplazar_marcas import shift

FAKE_CLI = '''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
a = sys.argv[1:]
if '--help' in a:
    print('--output-json-full --max-context --suppress-nst --flash-attn --vad-model --vad-samples-overlap --carry-initial-prompt')
    raise SystemExit(0)
with open(os.environ['TEST_CALLS'], 'a') as f: f.write(json.dumps(a) + '\\n')
mode = os.environ.get('TEST_MODE', 'ok')
repeat = mode == 'persistent' or (mode == 'repair' and '-mc' not in a)
text = 'Esta frase suficientemente larga se repite artificialmente varias veces.' if repeat else 'Hola che, this is a test con palabras de los dos idiomas.'
rows = []
for i in range(3 if repeat else 1):
    rows.append({'text': text, 'offsets': {'from': i * 1000, 'to': (i+1)*1000},
                 'timestamps': {'from': f'00:00:0{i},000', 'to': f'00:00:0{i+1},000'},
                 'tokens': [{'text': ' Hola', 'p': 0.9}]})
prefix = a[a.index('-of')+1]
Path(prefix + '.txt').write_text('\\n'.join(r['text'] for r in rows))
Path(prefix + '.srt').write_text('\\n\\n'.join(f'{i}\\n{r["timestamps"]["from"]} --> {r["timestamps"]["to"]}\\n{r["text"]}' for i,r in enumerate(rows,1)))
Path(prefix + '.json').write_text(json.dumps({'result': {'language': 'es'}, 'transcription': rows}))
'''


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='prueba-whisper-skill-')
        self.root = Path(self.tmp.name)
        self.audio = self.root / 'audio con espacios y ñ.wav'
        with wave.open(str(self.audio), 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(16000)
            f.writeframes(b'\x00\x00' * 16000 * 4)
        self.cli = self.root / 'fake-whisper'
        self.cli.write_text(FAKE_CLI, encoding='utf-8')
        self.cli.chmod(0o755)
        self.model = self.root / 'fake-model.bin'
        self.model.write_bytes(b'test model')
        self.out = self.root / 'salida'
        self.calls = self.root / 'calls.jsonl'
        self.env = dict(os.environ, TEST_CALLS=str(self.calls))
        self.command = [sys.executable, str(Path(__file__).with_name('transcribir.py')), str(self.audio),
                        '--output', str(self.out), '--cli', str(self.cli), '--model', str(self.model),
                        '--vad-model', str(self.model), '--cache', str(self.root / 'cache'), '--workers', '1']

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *extra, expected=0):
        result = subprocess.run(self.command + list(extra), env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def call_count(self):
        return len(self.calls.read_text().splitlines()) if self.calls.exists() else 0

    def state(self):
        return json.loads((self.out / '_proceso/estado.json').read_text())

    def test_resume_and_missing_output(self):
        original = self.audio.read_bytes()
        self.run_cli()
        self.run_cli('--workers', '2')
        self.assertEqual(self.call_count(), 1)
        (self.out / (self.audio.stem + '.srt')).unlink()
        self.run_cli('--verify-only', expected=1)
        self.run_cli()
        self.assertEqual(self.call_count(), 2)
        self.assertTrue(list((self.out / '_proceso').glob('antes-de-reprocesar-*')))
        self.assertEqual(self.audio.read_bytes(), original)
        self.run_cli('--verify-only')

    def test_one_repair_preserves_first_pass(self):
        self.env['TEST_MODE'] = 'repair'
        self.run_cli()
        self.assertEqual(self.call_count(), 2)
        self.assertTrue(self.state()['files'][self.audio.name]['repaired_without_context'])
        self.assertEqual(len(list((self.out / '_proceso/primeras-pasadas').glob('*'))), 3)

    def test_persistent_repetition_stops(self):
        self.env['TEST_MODE'] = 'persistent'
        self.run_cli(expected=1)
        self.assertEqual(self.call_count(), 2)
        self.assertEqual(self.state()['files'][self.audio.name]['status'], 'failed')
        self.assertFalse((self.out / (self.audio.stem + '.txt')).exists())

    def test_changed_configuration_does_not_overwrite(self):
        self.run_cli()
        before = (self.out / '_proceso/estado.json').read_bytes()
        self.run_cli('--language', 'en', expected=1)
        self.assertEqual(self.call_count(), 1)
        self.assertEqual((self.out / '_proceso/estado.json').read_bytes(), before)

    def test_dry_run_does_not_write_outputs(self):
        self.run_cli('--dry-run')
        self.assertFalse(self.out.exists())
        self.assertEqual(self.call_count(), 0)

    def test_changed_source_detected(self):
        self.run_cli()
        with self.audio.open('ab') as f:
            f.write(b'changed')
        self.run_cli('--verify-only', expected=1)

    def test_crop_shift_and_unavailable_token(self):
        raw = {'transcription': [
            {'text': '[Música]', 'offsets': {'from': 0, 'to': 10}},
            {'text': 'Hello, che', 'offsets': {'from': 1000, 'to': 2500},
             'tokens': [{'offsets': {'from': 1200, 'to': 1300}},
                        {'offsets': {'from': -1, 'to': -1}}]}]}
        shifted = shift(raw, 58000, omit_music=True)
        r = shifted['transcription'][0]
        self.assertEqual(r['timestamps']['from'], '00:00:59,000')
        self.assertEqual(r['timestamps']['to'], '00:01:00,500')
        self.assertEqual(r['tokens'][0]['offsets']['from'], 59200)
        self.assertEqual(r['tokens'][1]['offsets']['from'], -1)
        self.assertEqual(len(raw['transcription']), 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
