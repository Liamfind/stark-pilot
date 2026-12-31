"""Stark Pilot brand configuration, fork self-update source, and coexistence tests."""
import importlib.util
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from skill_pilot import brand, diagnostics, self_update, store, team, windows_install
from skill_pilot.web import server as web_server

ROOT = Path(__file__).resolve().parents[1]


class BrandConfigurationTests(unittest.TestCase):
    def test_dashboard_singleton_lock_does_not_collide_with_upstream_skill_pilot(self):
        lock_name = web_server.lock_path().name
        self.assertTrue(lock_name.startswith('stark-pilot-'), lock_name)
        self.assertFalse(lock_name.startswith('skill-pilot-'), lock_name)

    def test_windows_entries_and_ui_copy_use_stark_pilot_brand(self):
        entries = windows_install.entries(Path('/tmp/example-home'))
        self.assertEqual(entries[0].name, 'stark-pilot.cmd')
        self.assertEqual(entries[1].name, 'Stark Pilot.lnk')
        html = (ROOT / 'skill_pilot/web/static/index.html').read_text(encoding='utf-8')
        self.assertNotIn('Skill Pilot', html)

    def test_team_config_is_isolated_from_upstream_team_json_and_both_are_redacted(self):
        with tempfile.TemporaryDirectory(prefix='stark team isolate ') as folder:
            home = Path(folder).resolve()
            private = home / '.skill-pilot'
            private.mkdir()
            (private / 'team.json').write_text(
                '{"url":"https://company-hub.example","key":"company_token_123"}', encoding='utf-8')
            # Stark Pilot does not inherit upstream Skill Pilot's company hub config
            self.assertEqual(team.settings(home), {})

            (private / brand.TEAM_CONFIG_NAME).write_text(
                '{"url":"https://stark-hub.example","key":"stark_token_456"}', encoding='utf-8')
            self.assertEqual(team.settings(home), {'url': 'https://stark-hub.example', 'key': 'stark_token_456'})
            # Upstream company team.json remains untouched
            self.assertIn('company_token_123', (private / 'team.json').read_text(encoding='utf-8'))

            sanitizer = diagnostics._Sanitizer(home)
            cleaned = sanitizer.clean('leaked company_token_123 and stark_token_456')
            self.assertNotIn('company_token_123', cleaned)
            self.assertNotIn('stark_token_456', cleaned)

    def test_update_source_points_to_stark_pilot_fork(self):
        self.assertEqual(brand.APP_NAME, 'Stark Pilot')
        self.assertEqual(brand.CLI_NAME, 'stark-pilot')
        self.assertEqual(brand.UPDATE_REPO, 'Liamfind/stark-pilot')
        self.assertEqual(self_update.SOURCE, 'https://github.com/Liamfind/stark-pilot.git')
        self.assertEqual(self_update.OFFICIAL_API, 'https://api.github.com/repos/Liamfind/stark-pilot/')

    def test_stark_logo_assets_match_generator(self):
        spec = importlib.util.spec_from_file_location('make_stark_logo', ROOT / 'scripts/make-stark-logo.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual((ROOT / 'skill_pilot/web/static/favicon-stark.svg').read_text(encoding='utf-8'),
                         module.favicon_svg())
        self.assertEqual((ROOT / 'assets/StarkPilot.svg').read_text(encoding='utf-8'), module.app_svg())
        self.assertEqual((ROOT / 'assets/StarkPilot.icns').read_bytes()[:4], b'icns')

    @unittest.skipUnless(sys.platform == 'darwin', 'macOS app coexistence test')
    def test_install_coexists_with_original_skill_pilot_entries(self):
        with tempfile.TemporaryDirectory(prefix='stark pilot coexist ') as folder:
            root = Path(folder).resolve()
            home = root / 'User Home'
            home.mkdir()
            # Pre-seed an existing upstream Skill Pilot desktop app & CLI
            orig_app = home / 'Applications/Skill Pilot.app/Contents/Info.plist'
            orig_app.parent.mkdir(parents=True)
            orig_app.write_text('original-skill-pilot-app', encoding='utf-8')
            orig_cli = home / '.local/bin/skill-pilot'
            orig_cli.parent.mkdir(parents=True)
            orig_cli.write_text('#!/bin/sh\necho original\n', encoding='utf-8')

            code = root / 'Stark Pilot Repo'
            for name in ('scripts', 'assets', 'skill_pilot', 'docs', 'skill'):
                shutil.copytree(store.PROJECT / name, code / name, ignore=shutil.ignore_patterns('__pycache__'))
            tools = root / 'tools'
            tools.mkdir()
            (tools / 'python3').symlink_to(sys.executable)
            env = {'HOME': str(home), 'TMPDIR': tempfile.gettempdir(),
                   'PATH': f'{tools}:/usr/bin:/bin', 'PYTHONDONTWRITEBYTECODE': '1'}

            result = subprocess.run(['/bin/sh', str(code / 'scripts/build-app.sh')],
                                    cwd=root, env=env, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)

            # Original Skill Pilot entries remain untouched
            self.assertEqual(orig_app.read_text(encoding='utf-8'), 'original-skill-pilot-app')
            self.assertEqual(orig_cli.read_text(encoding='utf-8'), '#!/bin/sh\necho original\n')

            # Independent Stark Pilot entries exist and are valid
            stark_app = home / 'Applications' / brand.APP_BUNDLE_NAME
            stark_cli = home / '.local/bin' / brand.CLI_NAME
            self.assertTrue(stark_cli.is_file())
            info = plistlib.loads((stark_app / 'Contents/Info.plist').read_bytes())
            self.assertEqual(info['CFBundleName'], 'Stark Pilot')
            self.assertEqual(info['CFBundleIdentifier'], 'local.stark-pilot.dashboard')
            self.assertEqual(info['CFBundleIconFile'], 'StarkPilot.icns')
