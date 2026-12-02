"""Pure call interruption policy, independent of GTK and D-Bus."""
class Interruption:
    def __init__(self, auto_resume=False):
        self.active=False
        self.pending=False
        self.auto_resume=auto_resume
    def transition(self, active, playing):
        """Return pause/resume action once per authoritative transition."""
        if active is None:
            # Unknown service state is never permission to resume.
            self.pending=False
            return None
        if active == self.active:
            return None
        self.active=active
        if active:
            self.pending=bool(playing)
            return "pause" if playing else None
        resume=self.pending and self.auto_resume
        self.pending=False
        return "resume" if resume else None
    def manual(self):
        self.pending=False
