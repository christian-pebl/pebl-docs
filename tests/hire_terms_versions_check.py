"""Hire Terms versions stay frozen once published (9 Dec 2026).

    python tests/hire_terms_versions_check.py          (exit 0 = every check right)
    python tests/hire_terms_versions_check.py --selftest

Why: hirers accept "Hire Terms version N" on www.pebl-cic.co.uk/hire, and the acceptance record names only the
number. So the text of version N must never change after it is published, and every older version must stay online.

The rule for a change to docs/hire-and-warranty/hire-terms.md:
  1. copy the live page to hire-terms-v<N>.md (front matter `unlisted: true`, an "Archived version" note), unchanged
     below the note;
  2. raise "**Version:** N+1" and the effective date in hire-terms.md and add the old version to "Earlier versions";
  3. add the new hash below, and raise HIRE_TERMS_VERSION in pebl-website src/data/site.ts in the same batch.

The SHA-256 values below are of each file's text below its front matter, with the archive note removed for archived
versions, so the archived copy of a version must hash the same as that version did while it was current. They are
written by hand from the files at the commit that published them, never computed from the files at test time.
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, '..', 'docs', 'hire-and-warranty')
CURRENT = 3
FROZEN = {
    # version: sha256 of the body, as published
    1: '24815ec16fade65a8d74181e828711e70786811206b5319382bffc21422a61a8',
    2: '720c418f5dcd63547e225d4541de8ed1bc8cc546c29654d6b1034fbcbc70c906',
    3: '6933dd031e2acf078441bca554d40a21484620b4de69d39d1a7db5aab179025f',
}

fails = []


def check(label, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else f'  ({detail})'))
    if not ok:
        fails.append(label)


def body(text, archived):
    text = text.replace('\r\n', '\n')
    m = re.match(r'---\n.*?\n---\n', text, re.S)
    text = text[m.end():] if m else text
    if archived:
        # drop the archive note and the ", version N" the archive adds to the title
        text = re.sub(r'\n:::note\[Archived version\]\n.*?\n:::\n', '', text, count=1, flags=re.S)
        text = re.sub(r'^# Hire Terms and Conditions, version \d+$', '# Hire Terms and Conditions', text, count=1, flags=re.M)
    return text


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def run(directory):
    cur_path = os.path.join(directory, 'hire-terms.md')
    cur = open(cur_path, encoding='utf-8').read()
    m = re.search(r'^\*\*Version:\*\* (\d+)$', cur, re.M)
    check('hire-terms.md states its version', bool(m))
    shown = int(m.group(1)) if m else None
    check(f'hire-terms.md is version {CURRENT}', shown == CURRENT, str(shown))
    check(f'version {CURRENT} has a recorded hash', FROZEN.get(CURRENT, 'PENDING') != 'PENDING',
          f'add {digest(body(cur, False))} for version {CURRENT} to FROZEN once its text is final')
    if FROZEN.get(CURRENT, 'PENDING') != 'PENDING':
        check(f'hire-terms.md text matches the published version {CURRENT}', digest(body(cur, False)) == FROZEN[CURRENT],
              'the current version was edited: archive it and raise the version instead (see the docstring)')
    for v in range(1, CURRENT):
        p = os.path.join(directory, f'hire-terms-v{v}.md')
        check(f'version {v} is archived at hire-terms-v{v}.md', os.path.exists(p))
        if not os.path.exists(p):
            continue
        t = open(p, encoding='utf-8').read()
        check(f'hire-terms-v{v}.md is unlisted', re.search(r'^unlisted: true$', t, re.M) is not None)
        check(f'hire-terms-v{v}.md is unchanged', digest(body(t, True)) == FROZEN[v], digest(body(t, True)))
        check(f'hire-terms.md links to version {v}', f'./hire-terms-v{v}.md' in cur)
    for ch in (chr(0x2014), chr(0x2013)):
        for name in os.listdir(directory):
            if name.startswith('hire-terms'):
                check(f'{name}: no em or en dash (U+{ord(ch):04X})', ch not in open(os.path.join(directory, name), encoding='utf-8').read())


if '--selftest' in sys.argv:
    # Negative control: an edited archive and an edited current page must both fail.
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp()
    for n in os.listdir(DIR):
        if n.startswith('hire-terms'):
            shutil.copy(os.path.join(DIR, n), tmp)
    p = os.path.join(tmp, 'hire-terms-v1.md')
    open(p, 'a', encoding='utf-8').write('\nOne extra sentence.\n')
    p = os.path.join(tmp, 'hire-terms.md')
    open(p, 'a', encoding='utf-8').write('\nOne extra sentence.\n')
    run(tmp)
    want = {'hire-terms-v1.md is unchanged', f'hire-terms.md text matches the published version {CURRENT}'}
    missing = want - set(fails)
    shutil.rmtree(tmp)
    print('SELFTEST ' + ('PASS: both edits were caught' if not missing else f'FAIL: not caught {sorted(missing)}'))
    sys.exit(1 if missing else 0)

run(DIR)
print(f'{len(fails)} failing')
sys.exit(1 if fails else 0)
