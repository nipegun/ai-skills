#!/usr/bin/env python3
"""Crear candidatos TXT/SRT/JSON con las marcas de un recorte en tiempo del original."""
import argparse
import copy
import json
from pathlib import Path


def timestamp(ms):
    seconds, millis = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}'


def shift(data, offset_ms, omit_music=False):
    if offset_ms < 0:
        raise ValueError('El desplazamiento no puede ser negativo.')
    result = copy.deepcopy(data)
    records = []
    for record in result['transcription']:
        if omit_music and record['text'].strip().casefold() in ('música', 'musica', 'music', '[música]', '[music]'):
            continue
        for item in [record, *record.get('tokens', [])]:
            if 'offsets' in item:
                # Whisper puede usar -1 para marcas de tokens no disponibles.
                item['offsets'] = {k: v + offset_ms if v >= 0 else v for k, v in item['offsets'].items()}
                item['timestamps'] = {k: timestamp(v) if v >= 0 else item.get('timestamps', {}).get(k, '')
                                      for k, v in item['offsets'].items()}
        records.append(record)
    if not records:
        raise ValueError('No quedan segmentos; revisar la selección de voz.')
    result['transcription'] = records
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('json', type=Path)
    p.add_argument('--offset-seconds', type=float, required=True)
    p.add_argument('--source', type=Path, required=True, help='Audio original al que corresponden las marcas.')
    p.add_argument('--output-prefix', type=Path, required=True, help='Prefijo nuevo, sin extensión.')
    p.add_argument('--omit-music-labels', action='store_true')
    args = p.parse_args()
    source = args.source.expanduser().resolve(strict=True)
    prefix = args.output_prefix.expanduser().resolve()
    paths = [Path(str(prefix) + ext) for ext in ('.txt', '.srt', '.json')]
    if any(q.exists() for q in paths):
        raise ValueError('Ya existen candidatos con ese prefijo; elegir otro.')
    result = shift(json.loads(args.json.read_text(encoding='utf-8')), round(args.offset_seconds * 1000), args.omit_music_labels)
    result.setdefault('params', {}).update({'source_file': str(source), 'crop_offset_seconds': args.offset_seconds})
    records = result['transcription']
    txt = '\n'.join(r['text'].strip() for r in records) + '\n'
    srt = '\n\n'.join(f'{i}\n{r["timestamps"]["from"]} --> {r["timestamps"]["to"]}\n{r["text"].strip()}'
                       for i, r in enumerate(records, 1)) + '\n'
    prefix.parent.mkdir(parents=True, exist_ok=True)
    for dest, text in zip(paths, (txt, srt, json.dumps(result, ensure_ascii=False, indent=2) + '\n')):
        with dest.open('x', encoding='utf-8') as stream:
            stream.write(text)
    print('Candidatos creados: ' + str(prefix))


if __name__ == '__main__':
    main()
