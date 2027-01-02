"""Run after static generation with python3 scripts/test_newyear.py."""
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'public'
STORES = {'7-eleven', 'familymart', 'hilife', 'pxmart', 'wanjiafu'}
ITEMS = json.loads((ROOT / 'data/manual-lookups.json').read_text(encoding='utf8'))['lookups']
URL = 'https://card.meshthings.com/'


class NewYear(unittest.TestCase):
    def test_pages(self):
        targets = {'.', *STORES, *('product/' + item['id'] for item in ITEMS)}
        pages = {str(p.parent.relative_to(PUBLIC)): p for p in PUBLIC.rglob('index.html')}
        self.assertFalse((targets | {'scan', '2027'}) - pages.keys())
        for name, path in pages.items():
            with self.subTest(page=name):
                html = path.read_text(encoding='utf8')
                self.assertEqual(html.count(URL), int(name in targets))
                if name not in targets:
                    continue
                before, after = html.split(URL)
                self.assertIn('<a class="nycard on-ink', before)
                self.assertIn('免費做會動的', after.split('</a>')[0])
                if name == '.':
                    self.assertIn('id="stores"', before)
                    self.assertIn('id="search"', before)
                    self.assertNotIn('before-use', html)
                    self.assertIn('沒有條碼／不好掃', after)
                elif name == '7-eleven':
                    self.assertIn('class="jump"', before)
                    self.assertNotIn('class="group"', before)
                elif name in STORES:
                    self.assertEqual(before.split('class="wrap list"')[-1].count('class="sec-h"'), 1)
                    self.assertNotIn('class="flat"', before)
                else:
                    self.assertIn('class="expire"', before)
                    self.assertIn('in-product', before)


if __name__ == '__main__':
    unittest.main()
