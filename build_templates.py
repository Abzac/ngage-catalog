"""Make TF-1 game folders from the catalog's controller profiles and covers."""
import argparse
from pathlib import Path
import zipfile
from game_folders import game_folders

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
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / ALL_GAMES, 'w') as combined:
        for game_id, title, files in game_folders():
            root = 'Roms/N-Gage/' + title + '/'
            with zipfile.ZipFile(out / (game_id + '.zip'), 'w') as single:
                for name, data in files.items():
                    put(single, root + name, data)
                    put(combined, root + name, data)
    return out / ALL_GAMES


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'downloads')
    print(build(parser.parse_args().out))
