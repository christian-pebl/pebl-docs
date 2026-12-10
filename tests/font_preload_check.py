"""Check that the fonts the docs pages preload are the files their stylesheet uses.

    npm run build && python tests/font_preload_check.py        (exit 0 = every check right)

docusaurus.config.js preloads the heading and body fonts from /docs/fonts/, so a phone starts fetching them before
the stylesheet arrives. Until 10 Dec 2026 the stylesheet asked for hashed copies under /docs/assets/fonts/ instead,
so every visitor downloaded both fonts twice and the early fetch was wasted. In the built site (build/, or a folder
given as the first argument) this checks that
  - the pages preload at least one font;
  - every preloaded font is a url() in an @font-face rule of the built CSS;
  - every font url, preloaded or in the CSS, is a file in the build;
  - no font file is served under two names.
"""
import hashlib
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin

BUILD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build')
BASE = '/docs/'                  # baseUrl in docusaurus.config.js
fails = []


def check(ok, what):
    print(('ok    ' if ok else 'FAIL  ') + what)
    if not ok:
        fails.append(what)


class Preloads(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fonts = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'link' and a.get('rel') == 'preload' and a.get('as') == 'font':
            self.fonts.add(a.get('href'))


preloads, css_urls = set(), set()
for folder, _, files in os.walk(BUILD):
    for name in files:
        path = os.path.join(folder, name)
        served = BASE + os.path.relpath(path, BUILD).replace(os.sep, '/')
        if name.endswith('.html'):
            p = Preloads()
            p.feed(open(path, encoding='utf-8').read())
            preloads |= p.fonts
        elif name.endswith('.css'):
            for rule in re.findall(r'@font-face\s*\{([^}]*)\}', open(path, encoding='utf-8').read()):
                for url in re.findall(r'url\(\s*([^)]+?)\s*\)', rule):
                    css_urls.add(urljoin(served, url.strip('\'"')))

check(bool(preloads), f'the pages preload {len(preloads)} font(s)')
for url in sorted(preloads):
    check(url in css_urls, f'preloaded {url} is used by an @font-face rule')

names = {}
for url in sorted(preloads | css_urls):
    path = os.path.join(BUILD, *url[len(BASE):].split('/')) if url.startswith(BASE) else ''
    found = os.path.isfile(path)
    check(found, f'{url} is a file in the build')
    if found:
        names.setdefault(hashlib.sha256(open(path, 'rb').read()).hexdigest(), []).append(url)
for urls in names.values():
    check(len(urls) == 1, f'{urls[0]} is the only name for its file' if len(urls) == 1
          else f'one font file is served under {len(urls)} names: {", ".join(urls)}')

print(f'\n{"ALL RIGHT" if not fails else str(len(fails)) + " FAILED"}  ({BUILD})')
sys.exit(1 if fails else 0)
