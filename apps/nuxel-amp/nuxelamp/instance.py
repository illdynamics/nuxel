"""Per-user desktop data lock; the OS releases it on crash. No network listener."""
from pathlib import Path
import sys


class DesktopLock:
    def __init__(self, directory):
        path=Path(directory);path.mkdir(parents=True,exist_ok=True)
        self.file=(path/'instance.lock').open('a+b')
        self.file.seek(0,2)
        if self.file.tell()==0:self.file.write(b'\0');self.file.flush()
        self.file.seek(0)
        try:
            if sys.platform=='win32':
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.file.close();raise
    def close(self):
        self.file.close()
