"""Small platform boundary. The playback, library and visualizers stay shared."""
import os
import sys
from pathlib import Path


def desktop_platform(platform=None):
    p = sys.platform if platform is None else platform
    if p == 'win32':
        return 'windows'
    if p == 'darwin':
        return 'macos'
    return 'linux' if p.startswith('linux') else 'other'


def data_directory(glib_directory, platform=None, environ=None, home=None):
    p = desktop_platform(platform)
    env = os.environ if environ is None else environ
    home = Path.home() if home is None else Path(home)
    if env.get('NUXEL_AMP_DATA_DIR'):
        return Path(env['NUXEL_AMP_DATA_DIR'])
    if p == 'windows':
        return Path(env.get('LOCALAPPDATA') or home / 'AppData' / 'Local') / 'Nuxel Amp'
    if p == 'macos':
        return home / 'Library' / 'Application Support' / 'Nuxel Amp'
    return Path(glib_directory) / 'nuxel-amp'


def assets_directory():
    if os.environ.get('NUXEL_AMP_ASSETS'):
        return Path(os.environ['NUXEL_AMP_ASSETS'])
    return Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1])) / 'assets'


PLATFORM = desktop_platform()
LINUX = PLATFORM == 'linux'
