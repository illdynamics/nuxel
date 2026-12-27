import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ.setdefault("XDG_DATA_HOME", os.path.join(os.path.dirname(__file__), ".xdg-data"))
os.environ.setdefault("XDG_CONFIG_HOME", os.path.join(os.path.dirname(__file__), ".xdg-config"))
os.environ.setdefault("XDG_CACHE_HOME", os.path.join(os.path.dirname(__file__), ".xdg-cache"))
