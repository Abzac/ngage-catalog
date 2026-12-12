"""Rebuild the N-Gage static guide from the published catalog. Python 3.8+."""
import argparse
import base64
import hashlib
import importlib
import json
import os
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from game_folders import game_folders


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def write_atomic(path, text):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(text.encode('utf-8'))
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def clean_path(value):
    p = PurePosixPath(value)
    if not value or p.is_absolute() or '..' in p.parts or '\\' in value or ':' in value:
        raise ValueError(f'Unexpected relative path: {value!r}')
    return value


def render_page(template, data, manifest=None):
    if manifest is not None:
        image_module = importlib.import_module('PIL.Image')
        games = {g['id']: dict(g) for g in data['games']}
        data = dict(data, games=list(games.values()))
        for row in json.loads(manifest.read_bytes()):
            filename = manifest.parent / clean_path(row['file'])
            if (row['game'] not in games or not row['credit'].strip()
                    or not all(urlsplit(row[key]).scheme == 'https' and urlsplit(row[key]).hostname
                               for key in ('source', 'terms'))):
                raise ValueError(f'Incomplete media credit: {row.get("file")}')
            raw = filename.read_bytes()
            if hashlib.sha256(raw).hexdigest() != row['sha256']:
                raise ValueError(f'Approved image has changed: {filename.name}')
            with image_module.open(filename) as im:
                mime = {'PNG': 'image/png', 'JPEG': 'image/jpeg', 'WEBP': 'image/webp'}.get(im.format)
                if mime is None:
                    raise ValueError(f'Unsupported image format in {filename.name}: {im.format}')
                im.verify()
            image = {'src': 'data:' + mime + ';base64,' + base64.b64encode(raw).decode('ascii'),
                     'credit': row['credit'], 'url': row['source'], 'terms': row['terms']}
            games[row['game']].setdefault('photos', []).append(image)
    if template.count('__LIBRARY__') != 1:
        raise ValueError('Template needs one catalog placeholder')
    return template.replace('__LIBRARY__', compact(data).replace('<', '\\u003c'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approved-media', type=Path, help='Reviewed screenshots and their redistribution terms (requires Pillow)')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    data = json.loads((root / 'catalog.json').read_bytes())
    games = {game['id']: game for game in data['games']}
    folders = {}
    for game_id, title, files in game_folders():
        game = games[game_id]
        rows = [line.split(None, 2) for line in files['controls.keys'].decode('utf-8-sig').splitlines()
                if line.strip() and not line.lstrip().startswith('#')]
        if any(len(row) != 3 for row in rows):
            raise ValueError('Incomplete control binding for ' + title)
        game['spProfile'] = rows
        folders[game_id] = title
    catalog_path = root / 'catalog.json'
    if data != json.loads(catalog_path.read_bytes()):
        write_atomic(catalog_path, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    for game_id, title in folders.items():
        games[game_id]['templateFolder'] = title
    template = (root / 'site-template.html').read_text('utf-8')
    try:
        page = render_page(template, data, args.approved_media)
    except ModuleNotFoundError as exc:
        if exc.name != 'PIL':
            raise
        parser.error('--approved-media requires Pillow. Install it with: python -m pip install Pillow')
    write_atomic(root / 'index.html', page)
