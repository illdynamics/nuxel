"""Install web resources only, never native helpers or symlinks."""
from pathlib import Path
import shutil
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit

source = Path('../../..').resolve()
dest = Path(sys.argv[1]) / 'usr/share/nuxel/preview'
for name in ('pwa/nuxel-home', 'pwa/nuxel-common', 'assets'):
    base = source / name
    for path in base.rglob('*'):
        if (not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(base)
                or path.suffix.lower() not in {'.html', '.css', '.js', '.json', '.svg', '.png',
                                              '.webp', '.jpg', '.jpeg', '.woff', '.woff2', '.ttf'}):
            continue
        if name == 'assets' and (not path.relative_to(base).parts[0].startswith('nuxel-')
                                 or path.suffix.lower() not in {'.png', '.svg', '.webp', '.jpg', '.jpeg'}):
            continue
        target = dest / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)

index = dest / 'pwa/nuxel-home/index.html'


class Check(HTMLParser):
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        ref = values.get('src') if tag == 'script' else None
        if tag == 'link' and values.get('rel') == 'stylesheet':
            ref = values['href']
        if ref:
            path = urlsplit(ref).path
            target = dest / path[1:] if path.startswith('/') else index.parent / path
            if not target.is_file() or target.read_bytes().startswith(b'version https://git-lfs'):
                sys.exit(f'Missing Home dependency: {ref}')


Check().feed(index.read_text())
