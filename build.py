#!/usr/bin/env python3
"""Build the homepage into dist/: every page in src/ with the footer from footer.json, dated by the last commit."""
import datetime as dt
from pathlib import Path
import shutil
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
import site_footer  # noqa: E402

MARK = '<!-- site-footer -->'


def last_update():
    """The day of the last commit, Chicago time."""
    seconds = subprocess.run(['git', 'log', '-1', '--format=%ct'], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return dt.datetime.fromtimestamp(int(seconds), ZoneInfo('America/Chicago')).date()


def build(out, day):
    footer = site_footer.render(site_footer.load(ROOT / 'footer.json'), day)
    shutil.rmtree(out, ignore_errors=True)
    for page in sorted((ROOT / 'src').rglob('*.html')):
        text = page.read_text()
        if text.count(MARK) != 1:
            raise SystemExit(f'{page}: needs {MARK} once')
        target = out / page.relative_to(ROOT / 'src')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text.replace(MARK, footer))


if __name__ == '__main__':
    build(ROOT / 'dist', last_update())
