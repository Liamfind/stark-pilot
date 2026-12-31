"""Centralized brand identity and fork update-source constants for Stark Pilot."""

APP_NAME = 'Stark Pilot'
APP_BUNDLE_NAME = 'Stark Pilot.app'
EXECUTABLE_NAME = 'StarkPilot'
ICON_NAME = 'StarkPilot'
CLI_NAME = 'stark-pilot'
BUNDLE_ID = 'local.stark-pilot.dashboard'

UPDATE_REPO = 'Liamfind/stark-pilot'
UPDATE_SOURCE = f'https://github.com/{UPDATE_REPO}.git'
UPDATE_API = f'https://api.github.com/repos/{UPDATE_REPO}/'


def macos_entries(home):
    """Desktop and CLI entry paths managed by Stark Pilot on macOS."""
    return [home / 'Applications' / APP_BUNDLE_NAME, home / '.local/bin' / CLI_NAME]
