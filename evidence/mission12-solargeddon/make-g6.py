from pathlib import Path
src=Path('/root/cam-m12-final/qual-final/reconnect-final.py').read_text()
src=src.replace('here = Path(__file__).resolve().parent', 'here = Path("/root/cam-m12-final/qual-final")')
src=src.replace('node_name = os.environ.get("NUXEL_RECONNECT_NODE", "org.nuxel.Camera.main")','node_name = os.environ.get("NUXEL_RECONNECT_NODE", "org.nuxel.Camera.m12g6")')
Path('/root/cam-m12-final/solargeddon/reconnect6.py').write_text(src)
