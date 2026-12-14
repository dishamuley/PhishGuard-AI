"""Static contract checks complement, but do not replace, browser tests."""
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/"frontend"
class Parser(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.assets=[];self.nav=[]
    def handle_starttag(self,tag,attrs):
        data=dict(attrs)
        if "id" in data:self.ids.append(data["id"])
        if tag=="script":self.assets.append(data["src"])
        if tag=="link":self.assets.append(data["href"])
        if "data-page" in data:self.nav.append(data["data-page"])

class FrontendStaticTests(unittest.TestCase):
    def setUp(self):
        self.html=(ROOT/"index.html").read_text();self.js=(ROOT/"app.js").read_text();self.p=Parser();self.p.feed(self.html)
    def test_unique_ids_and_js_references(self):
        self.assertEqual(len(set(self.p.ids)),len(self.p.ids))
        self.assertFalse(set(re.findall(r'\$\("([^"]+)"\)',self.js))-set(self.p.ids))
    def test_local_assets(self):
        for asset in self.p.assets:self.assertTrue((ROOT/asset).is_file())
    def test_navigation(self):
        self.assertEqual(set(self.p.nav),{"dashboard","url","email","message","history","analytics","settings"})
    def test_safe_rendering(self):
        self.assertNotIn(".innerHTML",self.js);self.assertNotIn("eval(",self.js)
