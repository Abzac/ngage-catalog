"""Identify classic N-Gage applications in a local directory, ZIP or loose APP."""
import argparse
import hashlib
import json
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath


def canonical_app_path(value):
    parts = PurePosixPath(value.replace('\\', '/').casefold()).parts
    for i in range(len(parts) - 2, -1, -1):
        if parts[i] in ('app', 'apps') and (parts[i] == 'apps' or (i and parts[i - 1] == 'system')):
            return '/'.join(('system', 'apps', *parts[i + 1:]))
    return None


def stream_sha(stream, prefix=b''):
    sha = hashlib.sha256(prefix)
    for chunk in iter(lambda: stream.read(256 * 1024), b''):
        sha.update(chunk)
    return sha.hexdigest()


class Index:
    def __init__(self, recipes):
        self.digests = defaultdict(set)
        self.uid_names = defaultdict(set)
        self.paths = defaultdict(list)
        self.files = {}
        for game, variants in recipes['games'].items():
            for variant in variants:
                reference = (game, variant['label'])
                self.files[reference] = {p.casefold(): h for p, h in variant['card_files'].items()}
                for app in variant['apps']:
                    path = app['path']
                    self.digests[variant['card_files'][path]].add(reference)
                    uid = app.get('uid3')
                    if uid and uid != '00000000':
                        self.uid_names[(uid, PurePosixPath(path).name.casefold())].add(reference)
                    self.paths[path.casefold()].append((uid, reference))

    def sibling_evidence(self, candidates, app_path, sibling_digest):
        observed = [self.files[ref] for ref in candidates]
        shared_paths = set.intersection(*(set(files) for files in observed))
        directory = PurePosixPath(app_path).parent
        matching = set(candidates)
        evidence = []
        for path in sorted(shared_paths):
            peer = PurePosixPath(path)
            if peer.parent != directory or path == app_path or len({files[path] for files in observed}) < 2:
                continue
            actual = sibling_digest(peer.name)
            support = {ref for ref in candidates if self.files[ref][path] == actual}
            if support:
                evidence.append(path)
                matching.intersection_update(support)
        return matching, evidence

    def identify(self, filename, stream, sibling_digest=None):
        header = stream.read(20)
        digest = stream_sha(stream, header)
        uid = f'{int.from_bytes(header[8:12], "little"):08x}' if header[16:20] == b'EPOC' else None
        basename = PurePosixPath(filename.replace('\\', '/')).name.casefold()
        app_path = canonical_app_path(filename)
        expected = self.paths.get(app_path, ())
        candidates = self.digests.get(digest)
        method = 'known_bytes'
        if candidates and len(candidates) > 1:
            path_matches = candidates.intersection(ref for _, ref in expected)
            if path_matches and path_matches != candidates:
                candidates, method = path_matches, 'known_bytes_and_layout'
        if not candidates:
            candidates = self.uid_names.get((uid, basename))
            method = 'uid_and_app_name'
        if not candidates:
            candidates = {ref for expected_uid, ref in expected
                          if expected_uid in (None, '00000000') or uid in (None, '00000000') or uid == expected_uid}
            method = 'layout_only'
            if expected and not candidates:
                method = 'uid_conflict'
        if not candidates and method != 'uid_conflict':
            method = 'unknown'
        evidence = []
        if app_path and candidates and len(candidates) > 1 and sibling_digest is not None:
            narrowed, evidence = self.sibling_evidence(candidates, app_path, sibling_digest)
            if not narrowed:
                method = 'mixed_sibling_evidence'
            elif narrowed != candidates:
                candidates, method = narrowed, 'app_and_sibling_files'
        result = {'app': filename, 'sha256': digest, 'uid3': uid, 'match': method,
                  'candidates': [{'game': game, 'layout': layout} for game, layout in sorted(candidates or ())]}
        if evidence:
            result['sibling_evidence'] = evidence
        return result


def scan(path, index):
    items = sorted(path.rglob('*')) if path.is_dir() else [path]
    for item in items:
        if item.is_symlink() or not item.is_file():
            continue
        suffix = item.suffix.casefold()
        name = item.relative_to(path).as_posix() if path.is_dir() else item.name
        if suffix == '.app':
            def folder_digest(peer):
                matches = [p for p in item.parent.iterdir()
                           if p.name.casefold() == peer and not p.is_symlink() and p.is_file()]
                if len(matches) == 1:
                    with matches[0].open('rb') as other:
                        return stream_sha(other)
            with item.open('rb') as stream:
                yield index.identify(name, stream, folder_digest if path.is_dir() else None)
        elif suffix == '.zip':
            try:
                with zipfile.ZipFile(item) as archive:
                    members = defaultdict(list)
                    for entry in archive.infolist():
                        if not entry.is_dir():
                            members[entry.filename.replace('\\', '/').casefold()].append(entry)
                    for entry in archive.infolist():
                        if not entry.is_dir() and entry.filename.casefold().endswith('.app'):
                            member = name + '!/' + entry.filename
                            parent = PurePosixPath(entry.filename.replace('\\', '/').casefold()).parent
                            def zip_digest(peer):
                                matches = members.get((parent / peer).as_posix(), ())
                                if len(matches) == 1:
                                    with archive.open(matches[0]) as other:
                                        return stream_sha(other)
                            try:
                                with archive.open(entry) as stream:
                                    yield index.identify(member, stream, zip_digest)
                            except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
                                yield {'app': member, 'match': 'unreadable', 'error': str(exc)}
            except (OSError, zipfile.BadZipFile) as exc:
                yield {'archive': name, 'match': 'unreadable', 'error': str(exc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--recipes', type=Path, default=Path(__file__).with_name('card-recipes.json'))
    args = parser.parse_args()
    if not args.source.is_dir() and not (args.source.is_file() and args.source.suffix.casefold() in ('.app', '.zip')):
        parser.error('Expected an existing directory, .app or .zip')
    index = Index(json.loads(args.recipes.read_bytes()))
    for result in scan(args.source, index):
        print(json.dumps(result, ensure_ascii=True))


if __name__ == '__main__':
    main()
