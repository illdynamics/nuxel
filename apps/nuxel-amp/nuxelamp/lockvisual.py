"""Short renewable view lease; no audio/metadata exported unless opted in."""
import time
class LockVisual:
    def __init__(self, clock=time.monotonic):self.clock=clock;self.deadline=0.
    def request(self, enabled, playing):
        if not (enabled and playing):self.clear();return False
        self.deadline=self.clock()+1.2;return True
    def active(self, enabled, playing):return bool(enabled and playing and self.clock()<self.deadline)
    def clear(self):self.deadline=0.

def encode(levels,wave):
    return ([max(0,min(255,round(x*255))) for x in levels],
            [max(0,min(255,round((x+1)*127.5))) for x in wave])
