"""Dialog dispatcher.

Each method maps to a concrete, fully implemented dialog in one of the
``dialogs_*`` modules.  There are no placeholder dialogs.
"""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw  # noqa: E402

from . import dialogs_media as media  # noqa: E402
from . import dialogs_audio as audio  # noqa: E402
from . import dialogs_tools as tools  # noqa: E402


class Dialogs:
    def __init__(self, window):
        self.window = window
        self.app = window.app

    # ---- errors & about
    def error(self, message, actionable):
        dlg = Adw.MessageDialog(transient_for=self.window, heading=message,
                                body=actionable or "")
        dlg.add_response("ok", "OK")
        dlg.present()

    def about(self):
        tools.about(self.window)

    # ---- media
    def book_details(self, book=None):
        media.book_details(self.window, book)

    def edit_metadata(self, book=None):
        media.edit_metadata(self.window, book)

    def change_cover(self, book=None):
        media.change_cover(self.window, book)

    def bookmarks(self, book=None):
        media.bookmarks(self.window, book)

    def characters(self, book=None):
        media.characters(self.window, book)

    def notes(self, book=None):
        media.notes(self.window, book)

    def chapters(self, book=None):
        media.chapters(self.window, book)

    def history(self, book=None):
        media.history(self.window, book)

    def queue(self):
        media.queue(self.window)

    def speed(self):
        media.speed(self.window)

    def sleep_timer(self):
        media.sleep_timer(self.window)

    # ---- audio
    def equalizer(self):
        audio.equalizer(self.window)

    def volume_boost(self):
        audio.volume_boost(self.window)

    def audio_output(self):
        audio.audio_output(self.window)

    def subtitles(self):
        audio.subtitles(self.window)

    def statistics(self, book=None):
        audio.statistics(self.window, book)

    def diagnostics(self):
        audio.diagnostics(self.window)

    def shortcuts(self):
        audio.shortcuts(self.window)

    def first_run_wizard(self):
        audio.first_run_wizard(self.window)

    def roots(self):
        audio.roots(self.window)

    # ---- tools
    def migration(self):
        tools.migration(self.window)

    def backup(self):
        tools.backup(self.window)

    def convert(self):
        tools.convert(self.window)

    def casting(self):
        tools.casting(self.window)

    def toolbar_config(self):
        tools.toolbar_config(self.window)

    def preferences(self):
        tools.preferences(self.window)
