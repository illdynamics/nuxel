"""Dialogs and secondary windows (placeholder scaffold during bring-up)."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw  # noqa: E402


class Dialogs:
    def __init__(self, window):
        self.window = window
        self.app = window.app

    def error(self, message, actionable):
        dlg = Adw.MessageDialog(transient_for=self.window, heading=message,
                                body=actionable or "")
        dlg.add_response("ok", "OK")
        dlg.present()

    def about(self):
        dlg = Adw.AboutWindow(transient_for=self.window,
                              application_name="Nuxel Book Player",
                              application_icon="org.nuxel.BookPlayer",
                              developer_name="Nuxel",
                              version=self.app_version,
                              website="https://github.com/illdynamics/nuxel",
                              issue_url="https://github.com/illdynamics/nuxel/issues",
                              license_type=Gtk.License.MIT_X11)
        dlg.present()

    @property
    def app_version(self):
        from .. import APP_VERSION
        return APP_VERSION

    def __getattr__(self, name):
        def todo(*a, **kw):
            dlg = Adw.MessageDialog(transient_for=self.window,
                                    heading="Not implemented yet",
                                    body=f"{name} is still being built.")
            dlg.add_response("ok", "OK")
            dlg.present()
        return todo
