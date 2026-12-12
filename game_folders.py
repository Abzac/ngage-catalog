"""Read the copyable TF-1 templates. Only launcher assets go into releases."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def game_folders():
    titles = json.loads((ROOT / 'template-titles.json').read_bytes())
    library = ROOT / 'Roms/N-Gage'
    if len(set(name.casefold() for name in titles.values())) != len(titles):
        raise ValueError('Two template names refer to the same folder on TF-1')
    if set(titles.values()) != {p.name for p in library.iterdir() if p.is_dir()}:
        raise ValueError('Folder names must match template-titles.json')
    for game_id, title in sorted(titles.items()):
        if (not re.fullmatch('[a-z0-9-]+', game_id) or title in ('', '.', '..')
                or any(ch in title for ch in '<>:"/\\|?*')):
            raise ValueError('Invalid template: ' + title)
        game = library / title
        system = game / 'E/System'
        if not system.is_dir():
            raise ValueError('Missing template directory: ' + str(system))
        cover = (game / 'cover.png').read_bytes()
        keys = (game / 'controls.keys').read_bytes().replace(b'\r\n', b'\n')
        if not cover.startswith(b'\x89PNG\r\n\x1a\n') or not keys.strip():
            raise ValueError('Invalid cover or controls for ' + title)
        yield game_id, title, {'E/System/': b'', 'cover.png': cover, 'controls.keys': keys}
