"""Make TF-1 game folders from the catalog's controller profiles and covers."""
import argparse
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parent
ALL_GAMES = 'N-Gage-game-folders.zip'


def put(archive, path, data=b''):
    member = zipfile.ZipInfo(path, (2020, 1, 1, 0, 0, 0))
    member.create_system = 3
    directory = path.endswith('/')
    member.external_attr = (0o40755 if directory else 0o100644) << 16
    if directory:
        member.external_attr |= 0x10
    archive.writestr(member, data)


def build(out):
    titles = json.loads((ROOT / 'template-titles.json').read_bytes())
    catalog = json.loads((ROOT / 'catalog.json').read_bytes())
    available = {g['id'] for g in catalog['games'] if g['referenceInstalled'] and g['spProfile']}
    if set(titles) != available or len({t.casefold() for t in titles.values()}) != len(titles):
        raise ValueError('Template titles and catalog profiles differ')
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ROOT / 'keymaps.zip') as profiles, zipfile.ZipFile(out / ALL_GAMES, 'w') as combined:
        for game_id, title in sorted(titles.items()):
            if (not re.fullmatch('[a-z0-9-]+', game_id) or title in ('', '.', '..')
                    or any(ch in title for ch in '<>:"/\\|?*')):
                raise ValueError('Invalid template name: ' + title)
            root = 'Roms/N-Gage/' + title + '/'
            files = {'E/System/': b'', 'cover.png': (ROOT / 'media/template-covers' / (game_id + '.png')).read_bytes(),
                     'controls.keys': profiles.read('Keys/' + title + '.keys')}
            with zipfile.ZipFile(out / (game_id + '.zip'), 'w') as single:
                for name, data in files.items():
                    put(single, root + name, data)
                    put(combined, root + name, data)
    return out / ALL_GAMES


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'downloads')
    print(build(parser.parse_args().out))
