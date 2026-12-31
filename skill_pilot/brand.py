"""Centralized brand identity and fork update-source constants for Stark Pilot."""
from pathlib import Path

APP_NAME = 'Stark Pilot'
APP_BUNDLE_NAME = 'Stark Pilot.app'
EXECUTABLE_NAME = 'StarkPilot'
ICON_NAME = 'StarkPilot'
CLI_NAME = 'stark-pilot'
BUNDLE_ID = 'local.stark-pilot.dashboard'

TEAM_CONFIG_NAME = 'team-stark.json'
TEAM_SECRET_NAMES = ('team.json', TEAM_CONFIG_NAME)

UPDATE_REPO = 'Liamfind/stark-pilot'
UPDATE_SOURCE = f'https://github.com/{UPDATE_REPO}.git'
UPDATE_API = f'https://api.github.com/repos/{UPDATE_REPO}/'


def macos_entries(home):
    """Desktop and CLI entry paths managed by Stark Pilot on macOS."""
    home = Path(home)
    return [home / 'Applications' / APP_BUNDLE_NAME, home / '.local/bin' / CLI_NAME]


def windows_entries(home):
    """Desktop shortcut and CLI entry paths managed by Stark Pilot on Windows."""
    home = Path(home)
    return [home / '.local/bin' / f'{CLI_NAME}.cmd',
            home / f'AppData/Roaming/Microsoft/Windows/Start Menu/Programs/{APP_NAME}.lnk']
