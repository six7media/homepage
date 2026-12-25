"""The homepage stays static files that ask for nothing until something is clicked, with the footer on every page."""
import datetime as dt
from pathlib import Path
import re
import tempfile
import unittest

import build
import site_footer


class HomepageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.out = Path(temp.name) / 'dist'
        build.build(cls.out, dt.date(2026, 12, 24))
        cls.pages = {str(p.relative_to(cls.out)): p.read_text() for p in cls.out.rglob('*.html')}

    def test_no_scripts_and_nothing_loaded_from_elsewhere(self):
        for name, page in self.pages.items():
            self.assertNotRegex(page, r'(?i)<script|\son\w+=|javascript:', name)
            self.assertIn("default-src 'none'", page, name)
            loads = re.findall(r'<(?:link|img|iframe)[^>]*(?:href|src)="([^"]*)"|url\(([^)#][^)]*)\)', page)
            self.assertTrue(all((a or b).startswith('data:') for a, b in loads), name)

    def test_the_cut_down_marcellus_has_its_own_name(self):
        self.assertNotIn('Marcellus', self.pages['index.html'])
        self.assertIn('font-family:"Six7 Titles"', self.pages['index.html'])

    def test_the_duck_leads_to_a_random_article(self):
        self.assertIn('<a class="duck" href="https://en.wikipedia.org/wiki/special:random" rel="noreferrer"', self.pages['index.html'])

    def test_every_page_ends_with_the_right_footer(self):
        data = site_footer.load(build.ROOT / 'footer.json')
        base = 'https://home.test/'

        def fetch(url):
            path = url.removeprefix(base)
            return 200, url, self.pages[path + 'index.html'] if url.startswith(base) else ''
        for name in self.pages:
            self.assertEqual(site_footer.check(data, base + name.removesuffix('index.html'), fetch, dt.date(2026, 12, 24)), [], name)


if __name__ == '__main__':
    unittest.main()
