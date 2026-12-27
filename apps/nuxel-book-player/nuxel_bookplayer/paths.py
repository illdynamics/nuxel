"""XDG base-directory handling and application paths.

No application data is ever written into audiobook source folders.
"""
import os
from pathlib import Path

APP = "nuxel-bookplayer"
PORTABLE_MARKER = ".nuxel-bookplayer-portable.json"


def _xdg(env, default):
    value = os.environ.get(env)
    if value:
        return Path(value).expanduser()
    return Path.home() / default


def data_home() -> Path:
    return _xdg("XDG_DATA_HOME", ".local/share")


def config_home() -> Path:
    return _xdg("XDG_CONFIG_HOME", ".config")


def cache_home() -> Path:
    return _xdg("XDG_CACHE_HOME", ".cache")


def state_home() -> Path:
    return _xdg("XDG_STATE_HOME", ".local/state")


def data_dir(root=None) -> Path:
    return (Path(root) if root else data_home()) / APP


def config_dir(root=None) -> Path:
    return (Path(root) if root else config_home()) / APP


def cache_dir(root=None) -> Path:
    return (Path(root) if root else cache_home()) / APP


def state_dir(root=None) -> Path:
    return (Path(root) if root else state_home()) / APP


def database_path(root=None) -> Path:
    return data_dir(root) / "library.sqlite3"


def settings_path(root=None) -> Path:
    return config_dir(root) / "settings.json"


def artwork_cache_dir() -> Path:
    return cache_dir() / "artwork"


def thumbnail_cache_dir() -> Path:
    return cache_dir() / "thumbnails"


def log_dir() -> Path:
    return state_dir() / "logs"


def ensure_private(path: Path) -> Path:
    """Create a directory with user-only permissions."""
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path
