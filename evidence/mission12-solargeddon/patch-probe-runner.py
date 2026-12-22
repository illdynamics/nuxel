from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/reconnect-probe3.py')
s=p.read_text().replace('here = Path(__file__).resolve().parent','here = Path("/root/cam-m12-final/qual-final")')
p.write_text(s)
