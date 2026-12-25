#!/usr/bin/env python3
"""The site footer (register row D-14): print it for a page, or check it on a deployed site.

Standard library only. The wording lives in `footer.json`, so the app reads it from there and never retypes it:
    python3 scripts/site_footer.py html --date 2026-12-24
    python3 scripts/site_footer.py check --url https://<domain>/<slug>/

The footer is one element marked `data-site-footer`, in the HTML the server sends (not added by a script):
    © 2026 <company, linked> · December 24, 2026        the day the site was last updated
    <licence line, linked to the main repository>, <other repository>, ...
    <contact address> · Privacy                         a page on the project's own domain
A private repository is plain text (the main one) or left out (the others) until it is public.
"""
import argparse
import datetime as dt
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

AGENT = 'site-footer/1.0'
MODES = ('standard', 'custom', 'none')
MONTHS = ('January February March April May June July August September October November December').split()
DATE = re.compile('(' + '|'.join(MONTHS) + r') (\d\d?), (\d{4})')
SHARED = ('company', 'license', 'contact')   # what the owner's standard sets; the rest belongs to the project


def load(path):
    """footer.json, checked. Raises ValueError with every problem."""
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError) as error:
        raise ValueError(f'{path}: {error}') from None
    found = problems_in(data)
    if found:
        raise ValueError(f'{path}: ' + '; '.join(found))
    return data


def problems_in(data):
    if not isinstance(data, dict) or data.get('schema_version') != 1:
        return ['needs schema_version 1']
    found, mode = [], data.get('mode')
    if mode not in MODES:
        found.append(f'mode must be one of {", ".join(MODES)}')
    if mode in ('standard', 'custom'):
        company = data.get('company') or {}
        for name, value in [('company.name', company.get('name')), ('company.url', company.get('url')),
                            ('license', data.get('license')), ('contact', data.get('contact')),
                            ('privacy', data.get('privacy'))]:
            if not isinstance(value, str) or not value.strip():
                found.append(f'needs {name}')
        rows = data.get('repositories')
        if not isinstance(rows, list) or not rows or not all(
                isinstance(r, dict) and r.get('name') and str(r.get('url', '')).startswith('https://')
                and isinstance(r.get('public'), bool) for r in rows):
            found.append('needs repositories, the main one first, each with name, https url and public (true or false)')
    override = data.get('override')
    if mode == 'custom' or (mode == 'none' and (data.get('company') or {}).get('name')):
        if not isinstance(override, dict) or not all(override.get(k) for k in ('approved_by', 'date', 'reason')):
            found.append(f'mode {mode} needs override with approved_by, date and reason (the owner decides, D-14)')
    return found


def long_date(day):
    return f'{MONTHS[day.month - 1]} {day.day}, {day.year}'


def render(data, day, base='/'):
    """The footer's HTML. `base` is the path the site is served under."""
    e = html.escape
    company, repos = data['company'], data['repositories']
    first = e(data['license'])
    parts = [f'<a href="{e(repos[0]["url"])}">{first}</a>' if repos[0]['public'] else first]
    parts += [f'<a href="{e(r["url"])}">{e(r["name"])}</a>' for r in repos[1:] if r['public']]
    privacy = urllib.parse.urljoin(base, data['privacy'])
    return ('<footer class="site-footer-standard" data-site-footer>\n'
            f'  <p>© {day.year} <a href="{e(company["url"])}">{e(company["name"])}</a> · {long_date(day)}</p>\n'
            f'  <p>{", ".join(parts)}</p>\n'
            f'  <p><a href="mailto:{e(data["contact"])}">{e(data["contact"])}</a> · <a href="{e(privacy)}">Privacy</a></p>\n'
            '</footer>')


class Finder(HTMLParser):
    """The text and links inside the element marked data-site-footer."""
    VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.count, self.text, self.links, self.title = 0, 0, '', [], ''
        self._link, self._title = None, False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'title':
            self._title = True
        if self.depth:
            if tag not in self.VOID:
                self.depth += 1
            if tag == 'a':
                self._link = [attrs.get('href') or '', '']
        elif 'data-site-footer' in attrs:
            self.depth, self.count = 1, self.count + 1

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag == 'title':
            self._title = False
        if self.depth and tag not in self.VOID:
            if tag == 'a' and self._link:
                self.links.append((self._link[0], squeeze(self._link[1])))
                self._link = None
            self.depth -= 1
            self.text += ' '

    def handle_data(self, data):
        if self._title:
            self.title += data
        if self.depth:
            self.text += data
            if self._link:
                self._link[1] += data


def squeeze(text):
    return ' '.join(text.split())


def read(url, timeout=20):
    """(status, final url, body) for a visitor who isn't signed in; status 0 when the request failed."""
    if urllib.parse.urlsplit(url).scheme not in ('http', 'https'):
        return 0, url, ''
    request = urllib.request.Request(url, headers={'User-Agent': AGENT})
    try:
        # http and https only, checked above.
        # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.geturl(), response.read(2_000_000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as error:
        return error.code, url, ''
    except (urllib.error.URLError, OSError, ValueError):
        return 0, url, ''


def check(data, url, fetch=read, today=None):
    """Every problem with the footer at url, as sentences; an empty list means it is right."""
    if data['mode'] == 'none':
        return []
    status, final, body = fetch(url)
    if status != 200:
        return [f'the page answered HTTP {status}']
    page = Finder()
    page.feed(body)
    if not page.count:
        return ['no footer marked data-site-footer in the page']
    found, text, today = [], squeeze(page.text), today or dt.date.today()
    links = {label: urllib.parse.urljoin(final, href) for href, label in page.links}

    company = data['company']
    dates = [dt.date(int(y), MONTHS.index(m) + 1, int(d)) for m, d, y in DATE.findall(text)]
    if not dates:
        found.append('no full date, such as December 24, 2026')
    elif dates[0] > today + dt.timedelta(days=1):
        found.append(f'the date is in the future: {long_date(dates[0])}')
    if not re.search(rf'© {dates[0].year if dates else today.year} {re.escape(company["name"])}(?!\w)', text):
        found.append(f'no "© {dates[0].year if dates else today.year} {company["name"]}"')
    if links.get(company['name']) != company['url']:
        found.append(f'{company["name"]} does not link to {company["url"]}')

    main, *others = data['repositories']
    if data['license'] not in text:
        found.append(f'no licence line "{data["license"]}"')
    wanted = ([(data['license'], main)] if main['public'] else []) + [(r['name'], r) for r in others if r['public']]
    for label, repo in wanted:
        if links.get(label) != repo['url']:
            found.append(f'"{label}" does not link to {repo["url"]}')
        elif fetch(repo['url'])[0] != 200:
            found.append(f'{repo["url"]} does not open for a visitor')
    if not main['public'] and data['license'] in links:
        found.append('the licence line links to a repository that footer.json says is private')

    if links.get(data['contact']) != f'mailto:{data["contact"]}':
        found.append(f'no mail link for {data["contact"]}')
    privacy = links.get('Privacy')
    if not privacy:
        found.append('no Privacy link')
    elif urllib.parse.urlsplit(privacy).netloc != urllib.parse.urlsplit(final).netloc:
        found.append(f'the privacy page is on another domain: {privacy}')
    else:
        code, _, body = fetch(privacy)
        page = Finder()
        page.feed(body)
        if code != 200 or 'privacy' not in page.title.lower():
            found.append(f'no privacy page at {privacy} (HTTP {code}, title "{squeeze(page.title)}")')
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)
    for name, text in [('html', 'print the footer'), ('check', 'check a deployed site')]:
        sub = commands.add_parser(name, help=text)
        sub.add_argument('--file', default='footer.json')
        if name == 'html':
            sub.add_argument('--date', type=dt.date.fromisoformat, default=dt.date.today(), help='YYYY-MM-DD; default today')
            sub.add_argument('--base', default='/', help='the path the site is served under')
        else:
            sub.add_argument('--url', required=True)
    args = parser.parse_args(argv)
    try:
        data = load(args.file)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    if data['mode'] == 'none':
        print('footer.json turns the footer off for this project', file=sys.stderr)
        return 0
    if args.command == 'html':
        print(render(data, args.date, args.base))
        return 0
    found = check(data, args.url)
    print('\n'.join(f'FAIL {line}' for line in found) or 'PASS the footer is right')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
