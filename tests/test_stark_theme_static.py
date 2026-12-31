"""Static checks for Stark HUD theme assets, load order, and reduced-motion compliance."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from skill_pilot import look
from skill_pilot.web.assets import STATIC_TYPES

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'skill_pilot/web/static'


class StarkThemeStaticTests(unittest.TestCase):
    def test_stark_assets_are_registered_and_loaded_after_pixel(self):
        for path in ('/stark.css', '/stark.js', '/favicon-stark.svg'):
            self.assertIn(path, STATIC_TYPES)
            self.assertTrue((STATIC / STATIC_TYPES[path][0]).is_file())
        html = (STATIC / 'index.html').read_text(encoding='utf-8')
        self.assertLess(html.index('/pixel.css?token='), html.index('/stark.css?token='))
        self.assertLess(html.index('/pixel.js?token='), html.index('/stark.js?token='))
        self.assertLess(html.index('/stark.js?token='), html.index('/app.js?token='))

    def test_theme_choices_are_wired_in_html_and_app_js(self):
        html = (STATIC / 'index.html').read_text(encoding='utf-8')
        app = (STATIC / 'app.js').read_text(encoding='utf-8')
        tabs = html[html.index('id="theme-tabs"'):html.index('id="theme-note"')]
        self.assertEqual(sorted(re.findall(r'data-theme-choice="([\w-]+)"', tabs)), sorted(look.CHOICES['theme']))
        notes = app[app.index('const THEME_NOTES = {'):app.index('const FESTIVAL_NOTES = {')]
        for choice in look.CHOICES['theme']:
            self.assertIn(choice, notes)

    def test_stark_js_syntax_and_optional_chaining(self):
        app = (STATIC / 'app.js').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'SPStark(?!\?\.)', app), [])
        stark_js = (STATIC / 'stark.js').read_text(encoding='utf-8')
        self.assertIn('prefers-reduced-motion: reduce', stark_js)
        self.assertIn('reduced.matches', stark_js)
        if shutil.which('node'):
            subprocess.run(['node', '--check', str(STATIC / 'stark.js')], check=True)

    def test_stark_css_scopes_to_stark_themes_and_keeps_dark_light_variants(self):
        css = (STATIC / 'stark.css').read_text(encoding='utf-8')
        self.assertIn('html[data-theme="stark-dark"]', css)
        self.assertIn('html[data-theme="stark-light"]', css)
        self.assertNotIn('@import', css)
        self.assertNotIn('https://', css)


if __name__ == '__main__':
    unittest.main()
