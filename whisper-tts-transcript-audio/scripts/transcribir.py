#!/usr/bin/env python3
"""Lote local reanudable derivado del proceso de hacks4geeks; Python 3.10+."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import threading
import time

EXTENSIONS = {'.mp3', '.wav', '.flac', '.ogg', '.opus', '.m4a', '.aac',
              '.wma', '.aiff', '.aif', '.webm', '.mp4', '.mka'}
RESAMPLE = 'aresample=16000:resampler=soxr:precision=28'


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def fingerprint(path):
    stat = path.stat()
    return {'bytes': stat.st_size, 'mtime_ns': stat.st_mtime_ns}


def atomic_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name('.' + path.name + '.part')
    part.write_text(text, encoding='utf-8')
    os.replace(part, path)


def atomic_json(path, data):
    atomic_text(path, json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def outputs(out, stem):
    return [out / (stem + '.txt'), out / (stem + '.srt'),
            out / '_proceso' / 'segmentos' / (stem + '.json')]


def analyze(txt, srt, data, seconds, expected=('es', 'en')):
    if not txt.strip() or not srt.strip():
        raise ValueError('Texto o SRT vacío; revisar silencio, música o voz omitida.')
    records = data.get('transcription', [])
    if not records:
        raise ValueError('JSON sin segmentos.')
    previous_start = -1
    for item in records:
        start, end = item['offsets']['from'], item['offsets']['to']
        if start < 0 or end < start or start < previous_start:
            raise ValueError('Marcas de tiempo de segmentos inválidas.')
        if end > seconds * 1000 + 2000:
            raise ValueError('Un segmento excede la duración del audio en más de 2 s.')
        previous_start = start
    captions = re.findall(r'^\d\d+:\d\d:\d\d,\d{3} --> \d\d+:\d\d:\d\d,\d{3}$', srt, re.M)
    if len(captions) != len(records):
        raise ValueError('El SRT y el JSON tienen diferente número de segmentos.')
    lines = Counter(re.sub(r'\W+', ' ', r.get('text', '').lower()).strip() for r in records)
    repeated = [line for line, count in lines.items() if len(line) > 45 and count >= 3]
    words = len(re.findall(r'\w+', txt))
    probs = [t['p'] for r in records for t in r.get('tokens', [])
             if t.get('p') is not None and not t.get('text', '').startswith('[_')]
    language = data.get('result', {}).get('language')
    warnings = []
    if expected and language not in expected:
        warnings.append('Idioma detectado fuera de los esperados: ' + str(language))
    if words / max(seconds, 1) < 0.35:
        warnings.append('Densidad de palabras baja: revisar música, pausas o voz omitida.')
    if repeated:
        warnings.append('Segmentos repetidos: ' + str(len(repeated)))
    suspicious = [s for s in ('amara.org', 'subtítulos realizados por', 'subtitulos realizados por')
                  if s in txt.lower()]
    if suspicious:
        warnings.append('Posible alucinación de subtítulos: ' + ', '.join(suspicious))
    return {'word_count': words, 'detected_language': language,
            'mean_token_probability': round(sum(probs) / len(probs), 4) if probs else None,
            'warnings': warnings, 'repeated_long_segments': repeated}


def read_result(paths, seconds, expected):
    txt, srt, js = paths
    return analyze(txt.read_text(encoding='utf-8'), srt.read_text(encoding='utf-8'),
                   json.loads(js.read_text(encoding='utf-8')), seconds, expected)


def verify(out, state):
    problems, warnings = [], {}
    for name, item in state['files'].items():
        try:
            if item['status'] != 'completed':
                raise ValueError(item.get('error', 'Archivo no completado.'))
            if fingerprint(Path(item['input'])) != item['source']:
                raise ValueError('El tamaño o la fecha del audio original han cambiado.')
            paths = outputs(out, Path(name).stem)
            if [sha256(p) for p in paths] != item['output_sha256']:
                raise ValueError('Falta una salida o ha cambiado desde su publicación.')
            metrics = read_result(paths, item['audio_seconds'], state['configuration']['expected_languages'])
            if metrics['warnings']:
                warnings[name] = metrics['warnings']
        except (OSError, ValueError, KeyError, TypeError) as error:
            problems.append({'file': name, 'error': str(error)})
    report = {'verified_at': now(), 'audio_files': len(state['files']),
              'audio_hours': round(sum(x.get('audio_seconds', 0) for x in state['files'].values()) / 3600, 3),
              'total_words': sum(x.get('word_count', 0) for x in state['files'].values()),
              'problems': problems, 'warnings': warnings,
              'status': 'failed' if problems else ('needs_review' if warnings else 'verified'),
              'scope': 'Integridad y anomalías automáticas; no certifica exactitud ni todos los cambios de idioma.'}
    atomic_json(out / '_proceso' / 'verificacion-final.json', report)
    return report


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path, help='Audio o carpeta (sin recursión).')
    p.add_argument('--output', type=Path, help='Por defecto: transcripciones junto a los audios.')
    p.add_argument('--cli', type=Path, default=Path.home() / '.local/share/whisper.cpp/whisper-cli')
    p.add_argument('--model', type=Path, default=Path.home() / '.local/share/whisper.cpp/models/ggml-large-v3.bin')
    p.add_argument('--vad-model', type=Path, default=Path.home() / '.local/share/whisper.cpp/models/ggml-silero-v6.2.0.bin')
    p.add_argument('--language', default='auto', help='Idioma hablado: auto, es, en… No idioma de traducción.')
    p.add_argument('--expected-languages', default='es,en', help='Idiomas esperados separados por comas; vacío desactiva el aviso.')
    p.add_argument('--prompt', default='', help='Glosario breve del contenido; sin instrucciones de traducción.')
    p.add_argument('--workers', type=int, default=3)
    p.add_argument('--threads', type=int, default=5)
    p.add_argument('--cpu', action='store_true', help='Usar -ng; requiere --workers 1.')
    p.add_argument('--no-vad', action='store_true', help='Revisión de voz omitida o cantada.')
    p.add_argument('--no-context', action='store_true', help='Empezar directamente con -mc 0.')
    p.add_argument('--cache', type=Path, default=Path.home() / '.cache/whispercpp-transcript')
    p.add_argument('--dry-run', action='store_true', help='Comprobar dependencias y mostrar el plan, sin transcribir ni escribir salidas.')
    p.add_argument('--verify-only', action='store_true', help='Verificar el estado existente sin cargar modelos.')
    return p


def main():
    args = parser().parse_args()
    if args.workers < 1 or args.threads < 1:
        raise ValueError('workers y threads deben ser positivos.')
    if args.cpu and args.workers != 1:
        raise ValueError('Para CPU, usar --cpu --workers 1.')
    source = args.input.expanduser().resolve(strict=True)
    base = source if source.is_dir() else source.parent
    sources = sorted(p for p in base.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONS) if source.is_dir() else [source]
    if not sources or any(p.suffix.lower() not in EXTENSIONS for p in sources):
        raise ValueError('No hay audios compatibles en la selección.')
    if len({p.stem.casefold() for p in sources}) != len(sources):
        raise ValueError('Nombres de salida duplicados; separar estos audios en lotes distintos.')
    out = (args.output or base / 'transcripciones').expanduser().resolve()
    if out == base:
        raise ValueError('Usar una carpeta de salida separada de los audios.')
    meta = out / '_proceso'
    state_path = meta / 'estado.json'
    if args.verify_only and args.dry_run:
        raise ValueError('Elegir --verify-only o --dry-run.')
    env = os.environ.copy()
    env.pop('LD_LIBRARY_PATH', None)
    env.pop('LD_PRELOAD', None)
    expected = [s.strip() for s in args.expected_languages.split(',') if s.strip()]
    if not args.verify_only:
        for attr in ('cli', 'model', 'vad_model'):
            if attr == 'vad_model' and args.no_vad:
                continue
            path = getattr(args, attr).expanduser().resolve(strict=True)
            if not path.is_file():
                raise ValueError('Falta un archivo requerido: ' + str(path))
            setattr(args, attr, path)
        for program in ('ffmpeg', 'ffprobe'):
            if not shutil.which(program):
                raise ValueError('Falta ' + program)
        help_result = subprocess.run([str(args.cli), '--help'], capture_output=True, text=True, env=env, check=True)
        help_text = help_result.stdout + help_result.stderr
        required = ['--output-json-full', '--max-context', '--suppress-nst', '--flash-attn']
        if not args.no_vad:
            required += ['--vad-model', '--vad-samples-overlap']
        if args.prompt:
            required += ['--carry-initial-prompt']
        if any(flag not in help_text for flag in required):
            raise ValueError('Esta versión de whisper-cli no admite los parámetros requeridos.')
        options = ['-l', args.language, '-t', str(args.threads), '-bs', '8', '-bo', '8', '-sns']
        options += ['-ng'] if args.cpu else ['-fa']
        if args.prompt:
            options += ['--prompt', args.prompt, '--carry-initial-prompt']
        if not args.no_vad:
            options += ['--vad', '-vm', str(args.vad_model), '-vt', '0.35', '-vspd', '100', '-vsd', '700', '-vp', '300', '-vo', '0.10']
        if args.no_context:
            options += ['-mc', '0']
        config = {'pipeline_version': 1, 'source_directory': str(base), 'cli': str(args.cli),
                  'cli_sha256': sha256(args.cli), 'model': str(args.model), 'model_sha256': sha256(args.model),
                  'vad_sha256': None if args.no_vad else sha256(args.vad_model),
                  'options': options, 'translation': False, 'repair_policy': 1,
                  'expected_languages': expected, 'audio_conversion': RESAMPLE + '; mono pcm_f32le',
                  'ffmpeg_version': subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, env=env, check=True).stdout.splitlines()[0]}
        signature = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
        if args.dry_run:
            print(json.dumps({'sources': [str(p) for p in sources], 'output': str(out),
                              'workers': args.workers, 'configuration': config}, ensure_ascii=False, indent=2))
            return 0
    cache = args.cache.expanduser().resolve() / hashlib.sha256(str(out).encode()).hexdigest()[:20]
    cache.mkdir(parents=True, exist_ok=True)
    with (cache / 'lote.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Ya hay otro proceso utilizando esta salida.')
        previous = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {}
        if args.verify_only:
            if not previous:
                raise ValueError('No existe estado.json para verificar.')
            report = verify(out, previous)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 1 if report['problems'] else (2 if report['warnings'] else 0)
        if previous and previous.get('signature') != signature:
            raise ValueError('La configuración difiere del lote existente. Usar otra --output para conservarlo.')
        for p in sources:
            if p.name not in previous.get('files', {}) and any(q.exists() for q in outputs(out, p.stem)):
                raise ValueError('Hay salidas sin estado para ' + p.name + '; usar otra --output.')
        for folder in (out, meta, meta / 'registros', meta / 'segmentos'):
            folder.mkdir(parents=True, exist_ok=True)
        state = {'configuration': config, 'signature': signature, 'status': 'running',
                 'started_at': now(), 'pid': os.getpid(), 'workers': args.workers, 'files': {}}
        # Retener entradas anteriores al procesar una selección del mismo lote.
        state['files'].update(previous.get('files', {}))
        for p in sources:
            old = state['files'].get(p.name, {})
            fp = fingerprint(p)
            paths = outputs(out, p.stem)
            reusable = (old.get('source') == fp and old.get('input') == str(p)
                        and old.get('status') == 'completed' and all(q.is_file() for q in paths)
                        and old.get('output_sha256') == [sha256(q) for q in paths])
            if not reusable:
                # Conservar resultados anteriores incluso ante una reanudación parcial.
                if any(q.exists() for q in paths):
                    backup = Path(tempfile.mkdtemp(prefix='antes-de-reprocesar-', dir=meta))
                    for q in paths:
                        if q.exists():
                            shutil.copyfile(q, backup / q.name)
                    atomic_json(backup / 'estado-anterior.json', old)
                state['files'][p.name] = {'input': str(p), 'source': fp, 'status': 'pending'}
        atomic_text(meta / 'script-transcripcion.py', Path(__file__).read_text(encoding='utf-8'))
        guard = threading.RLock()
        start_time = time.monotonic()

        def save():
            with guard:
                state['updated_at'] = now()
                state['total_files'] = len(state['files'])
                state['completed_files'] = sum(x['status'] == 'completed' for x in state['files'].values())
                state['failed_files'] = sum(x['status'] == 'failed' for x in state['files'].values())
                atomic_json(state_path, state)

        def update(name, **values):
            with guard:
                state['files'][name].update(values)
                save()

        def execute(command, log):
            rendered = shlex.join(command)
            with guard:
                with (meta / 'comandos-ejecutados.txt').open('a', encoding='utf-8') as stream:
                    stream.write('\n# ' + now() + '\n' + rendered + '\n')
            log.write('\nCOMANDO: ' + rendered + '\n')
            log.flush()
            subprocess.run(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                           cwd='/', env=env, check=True)

        def transcribe(p):
            if state['files'][p.name]['status'] == 'completed':
                return
            begin = time.monotonic()
            update(p.name, status='processing', started_at=now())
            print('INICIO ' + p.name, flush=True)
            with tempfile.TemporaryDirectory(prefix='audio-', dir=cache) as temp:
                work = Path(temp)
                log_path = work / 'proceso.log'
                try:
                    with log_path.open('w', encoding='utf-8') as log:
                        probe = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(p)]
                        result = subprocess.run(probe, capture_output=True, text=True, env=env, check=True)
                        seconds = float(json.loads(result.stdout)['format']['duration'])
                        if not math.isfinite(seconds) or seconds <= 0:
                            raise ValueError('Duración de audio inválida.')
                        update(p.name, audio_seconds=seconds)
                        decode = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-threads', '1',
                                  '-i', str(p), '-vn', '-ac', '1', '-af', RESAMPLE, '-c:a', 'pcm_f32le', str(work / 'audio.wav')]
                        command = [str(args.cli), '-m', str(args.model), *options, '-f', str(work / 'audio.wav'),
                                   '-otxt', '-osrt', '-ojf', '-of', str(work / 'transcripcion')]
                        execute(decode, log)
                        execute(command, log)
                        candidates = [work / ('transcripcion' + ext) for ext in ('.txt', '.srt', '.json')]
                        metrics = read_result(candidates, seconds, expected)
                        repaired = args.no_context
                        if metrics['repeated_long_segments'] and not repaired:
                            first = meta / 'primeras-pasadas'
                            first.mkdir(exist_ok=True)
                            for candidate in candidates:
                                shutil.copyfile(candidate, first / (p.stem + candidate.suffix))
                            command += ['-mc', '0']
                            print('SEGUNDA PASADA SIN CONTEXTO ' + p.name, flush=True)
                            execute(command, log)
                            repaired = True
                            metrics = read_result(candidates, seconds, expected)
                        if metrics['repeated_long_segments']:
                            review = Path(tempfile.mkdtemp(prefix='revisar-repeticiones-', dir=meta))
                            for candidate in candidates:
                                shutil.copyfile(candidate, review / (p.stem + candidate.suffix))
                            raise ValueError('Persisten repeticiones; revisar los candidatos en ' + str(review))
                    if fingerprint(p) != state['files'][p.name]['source']:
                        raise ValueError('El audio cambió durante la transcripción.')
                    destinations = outputs(out, p.stem)
                    for candidate, dest in zip(candidates, destinations):
                        part = dest.with_name('.' + dest.name + '.part')
                        shutil.copyfile(candidate, part)
                        os.replace(part, dest)
                    update(p.name, status='completed', completed_at=now(),
                           wall_seconds=round(time.monotonic() - begin, 2),
                           repaired_without_context=repaired,
                           output_sha256=[sha256(q) for q in destinations], **metrics)
                    print('COMPLETADO ' + p.name + '; avisos=' + repr(metrics['warnings']), flush=True)
                except Exception as error:
                    update(p.name, status='failed', error=repr(error), wall_seconds=round(time.monotonic() - begin, 2))
                    print('ERROR ' + p.name + ': ' + repr(error), flush=True)
                finally:
                    if log_path.exists():
                        shutil.copyfile(log_path, meta / 'registros' / (p.stem + '.log'))

        stop = threading.Event()

        def heartbeat():
            while not stop.wait(30):
                with guard:
                    save()
                    print(f'PROGRESO {state["completed_files"]}/{state["total_files"]}; errores={state["failed_files"]}', flush=True)

        save()
        pulse = threading.Thread(target=heartbeat, daemon=True)
        pulse.start()
        try:
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                for future in as_completed([pool.submit(transcribe, p) for p in sources]):
                    future.result()
            state['status'] = 'completed_with_errors' if state['failed_files'] else 'completed'
            state['finished_at'] = now()
            state['elapsed_seconds'] = round(time.monotonic() - start_time, 2)
        finally:
            stop.set()
            pulse.join()
            save()
        report = verify(out, state)
        print('VERIFICACIÓN ' + report['status'], flush=True)
        return 1 if report['problems'] else (2 if report['warnings'] else 0)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(str(error))
