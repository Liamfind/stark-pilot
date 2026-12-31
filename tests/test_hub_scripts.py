"""Validation for Phase 3A (MBP) and Phase 3B (cloud Linux) Team Hub scripts and templates."""
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HUB_SCRIPTS_DIR = ROOT / 'scripts/hub'


class HubDeploymentKitTests(unittest.TestCase):
    def test_shell_scripts_have_valid_syntax_and_no_open_flag(self):
        scripts = sorted(HUB_SCRIPTS_DIR.rglob('*.sh'))
        self.assertGreaterEqual(len(scripts), 4)
        for script in scripts:
            result = subprocess.run(['bash', '-n', str(script)], capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, f'{script}: {result.stderr}')
            non_comments = '\n'.join(
                line for line in script.read_text(encoding='utf-8').splitlines()
                if not line.lstrip().startswith('#')
            )
            self.assertNotIn('--open', non_comments, f'Public hub scripts must not enable --open: {script}')

    def test_cloud_templates_enforce_loopback_and_upload_limit(self):
        service = '\n'.join(
            line for line in (HUB_SCRIPTS_DIR / 'cloud/stark-pilot-hub.service.template').read_text(encoding='utf-8').splitlines()
            if not line.lstrip().startswith('#')
        )
        self.assertIn('--host 127.0.0.1', service)
        self.assertNotIn('--open', service)
        caddy = (HUB_SCRIPTS_DIR / 'cloud/Caddyfile.template').read_text(encoding='utf-8')
        self.assertIn('max_size 55MB', caddy)
        self.assertIn('reverse_proxy 127.0.0.1:8765', caddy)
        self.assertIn('path /api/*', caddy)

    def test_backup_script_archives_and_restores_hub_members(self):
        with tempfile.TemporaryDirectory(prefix='stark hub backup ') as folder:
            root = Path(folder).resolve()
            data_dir = root / 'Hub Data'
            backup_dir = root / 'Backups'
            restore_dir = root / 'Restored'
            data_dir.mkdir()
            restore_dir.mkdir()

            add = subprocess.run(
                [sys.executable, '-B', '-m', 'skill_pilot', 'hub', 'add-member', 'Test Member', '--data', str(data_dir)],
                cwd=ROOT, capture_output=True, text=True, check=True, timeout=15,
            )
            self.assertIn('Test Member', add.stdout)

            backup = subprocess.run(
                ['bash', str(HUB_SCRIPTS_DIR / 'backup-hub.sh'), '--data', str(data_dir), '--out', str(backup_dir), '--keep', '3'],
                cwd=ROOT, capture_output=True, text=True, check=True, timeout=15,
            )
            self.assertIn('备份完成', backup.stdout)
            archives = list(backup_dir.glob('stark-hub-data-*.tar.gz'))
            self.assertEqual(len(archives), 1)

            with tarfile.open(archives[0], 'r:gz') as tar:
                tar.extractall(restore_dir, filter='data')
            restored_data = restore_dir / 'Hub Data'
            members = subprocess.run(
                [sys.executable, '-B', '-m', 'skill_pilot', 'hub', 'members', '--data', str(restored_data)],
                cwd=ROOT, capture_output=True, text=True, check=True, timeout=15,
            )
            self.assertIn('Test Member', members.stdout)


if __name__ == '__main__':
    unittest.main()
