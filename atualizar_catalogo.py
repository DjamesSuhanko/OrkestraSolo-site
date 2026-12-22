#!/usr/bin/env python3
"""Inclui ou atualiza fundos WebP em backgrounds/catalog.json, sem publicar."""

import argparse
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
BACKGROUNDS = ROOT / 'backgrounds'
CATALOG = BACKGROUNDS / 'catalog.json'
MAX_IMAGE_BYTES = 32 * 1024 * 1024
MAX_CATALOG_BYTES = 1024 * 1024
ID_PATTERN = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}')
DEFAULT_ID = 'orkestra_video_background'


def load_catalog():
    if not CATALOG.exists():
        return {'version': 1, 'images': []}
    if CATALOG.stat().st_size > MAX_CATALOG_BYTES:
        raise ValueError('O catálogo excede o limite de 1 MiB do app.')
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    if (not isinstance(catalog, dict) or type(catalog.get('version')) is not int
            or catalog['version'] != 1 or not isinstance(catalog.get('images'), list)):
        raise ValueError('Catálogo existente inválido ou com versão não suportada; arquivo preservado.')
    seen = set()
    for entry in catalog['images']:
        identifier = entry.get('id') if isinstance(entry, dict) else None
        if (not isinstance(identifier, str) or not ID_PATTERN.fullmatch(identifier)
                or identifier == DEFAULT_ID or identifier in seen):
            raise ValueError('O catálogo existente contém IDs inválidos/duplicados; arquivo preservado.')
        seen.add(identifier)
    return catalog


def resolve_image(argument):
    path = Path(argument).expanduser()
    if not path.is_absolute():
        path = ROOT / path
        if not path.exists() and len(Path(argument).parts) == 1:
            path = BACKGROUNDS / argument
    path = path.resolve(strict=True)
    if not path.is_relative_to(BACKGROUNDS.resolve()) or not path.is_file():
        raise ValueError(f'Coloque a imagem dentro de {BACKGROUNDS} antes de cadastrá-la.')
    if path.suffix.lower() != '.webp':
        raise ValueError(f'{path.name}: o app aceita fundos WebP.')
    return path


def image_metadata(path):
    try:
        from PIL import Image
    except ImportError as error:
        raise ValueError('Instale Pillow: python3 -m pip install -r requirements.txt') from error
    with path.open('rb') as source:
        data = source.read(MAX_IMAGE_BYTES + 1)
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f'{path.name}: o arquivo deve ter até 32 MiB.')
    try:
        with Image.open(BytesIO(data)) as image:
            width, height = image.size
            if image.format != 'WEBP':
                raise ValueError(f'{path.name}: o conteúdo não é WebP.')
            if width != height * 3:
                raise ValueError(f'{path.name}: proporção {width}×{height} incompatível; use 3:1, por exemplo 1200×400.')
            if not (0 < width <= 16384 and 0 < height <= 16384) or width * height > 8000000:
                raise ValueError(f'{path.name}: o app aceita até 8 milhões de pixels e 16384 por dimensão.')
            image.load()
    except Image.DecompressionBombError as error:
        raise ValueError(f'{path.name}: imagem grande demais para o app.') from error
    return {'width': width, 'height': height, 'sizeBytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}


def update_image(catalog, path, options):
    relative = path.relative_to(BACKGROUNDS.resolve())
    url = quote(relative.as_posix(), safe='/')
    entries = catalog['images']
    current = next((entry for entry in entries if entry.get('url') == url), None)
    generated_id = re.sub(r'[^a-z0-9_-]+', '_', relative.with_suffix('').as_posix().lower())
    identifier = current['id'] if current else options.id or generated_id
    if current and options.id is not None and options.id != identifier:
        raise ValueError('O ID de uma imagem já cadastrada deve ser mantido.')
    if not ID_PATTERN.fullmatch(identifier) or identifier == DEFAULT_ID:
        raise ValueError(f'ID inválido: {identifier!r}. Use --id com 1–64 letras minúsculas, números, hífen ou sublinhado, iniciando por letra/número.')
    if any(entry is not current and entry['id'] == identifier for entry in entries):
        raise ValueError(f'O ID {identifier!r} já pertence a outra imagem. Informe outro com --id.')
    title = options.titulo if options.titulo is not None else (
        current.get('title') if current else path.stem.removeprefix('orkestra_solo_').replace('_', ' ').replace('-', ' ').title())
    if not isinstance(title, str) or not title.strip():
        raise ValueError('O título não pode ficar vazio.')
    description = options.descricao if options.descricao is not None else (
        current.get('description', '') if current else f'Fundo {title} para compor seu VideoMusic.')
    entry = dict(current) if current else {}
    entry.update({'id': identifier, 'title': title.strip(), 'description': description,
                  'thumbnail': entry.get('thumbnail', url), 'url': url})
    entry.update(image_metadata(path))
    if current is None:
        entries.append(entry)
    else:
        entries[entries.index(current)] = entry
    return f"{path.name}: {entry['width']}×{entry['height']}, {entry['sizeBytes']} bytes · {entry['title']}"


def save_catalog(catalog):
    data = (json.dumps(catalog, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if len(data) > MAX_CATALOG_BYTES:
        raise ValueError('O catálogo resultante excederia 1 MiB; arquivo existente preservado.')
    if CATALOG.exists() and CATALOG.read_bytes() == data:
        return False
    mode = stat.S_IMODE(CATALOG.stat().st_mode) if CATALOG.exists() else 0o644
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=BACKGROUNDS, prefix='.catalog-', suffix='.tmp', delete=False) as output:
            temporary = output.name
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, CATALOG)
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('imagens', nargs='+', help='Nome ou caminho de um ou mais WebP já presentes em backgrounds/.')
    parser.add_argument('--titulo', help='Título do card (somente com uma imagem).')
    parser.add_argument('--descricao', help='Descrição do card (somente com uma imagem).')
    parser.add_argument('--id', help='ID para uma imagem nova (somente com uma imagem).')
    options = parser.parse_args()
    if len(options.imagens) > 1 and any(value is not None for value in (options.id, options.titulo, options.descricao)):
        parser.error('--titulo, --descricao e --id só podem ser usados com uma imagem por vez.')
    try:
        catalog = load_catalog()
        reports = [update_image(catalog, resolve_image(argument), options) for argument in options.imagens]
        changed = save_catalog(catalog)
    except (OSError, ValueError) as error:
        print(f'ERRO: {error}', file=sys.stderr)
        return 1
    for report in reports:
        print(report)
    print(f"{CATALOG}: {'atualizado' if changed else 'sem alterações'}; {len(catalog['images'])} fundos.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
