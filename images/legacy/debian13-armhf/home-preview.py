#!/usr/bin/python3
"""Display the repository Home frontend without a privileged native bridge."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
from pathlib import Path
import shutil
import threading
from urllib.parse import unquote, urlsplit

ROOT = Path('/usr/share/nuxel/preview')


class Assets(BaseHTTPRequestHandler):
    def do_GET(self):
        path = (ROOT / unquote(urlsplit(self.path).path).lstrip('/')).resolve()
        if (self.headers.get('Host') != '%s:%d' % self.server.server_address
                or not path.is_relative_to(ROOT) or not path.is_file()):
            self.send_error(404)
            return
        with path.open('rb') as stream:
            self.send_response(200)
            self.send_header('Content-Type', mimetypes.guess_type(path)[0] or 'application/octet-stream')
            self.send_header('Content-Length', str(path.stat().st_size))
            self.send_header('Content-Security-Policy',
                             "default-src 'self' data: blob:; script-src 'self' 'unsafe-inline'; "
                             "style-src 'self' 'unsafe-inline'; connect-src 'self'; "
                             "worker-src 'none'; frame-src 'none'; form-action 'none'")
            self.end_headers()
            shutil.copyfileobj(stream, self.wfile)

    def log_message(self, *args):
        pass


def main():
    import gi
    gi.require_version('Gtk', '4.0')
    gi.require_version('WebKit', '6.0')
    from gi.repository import Gtk, WebKit
    app = Gtk.Application(application_id='org.nuxel.HomePreview')

    def activate(application):
        if application.get_active_window():
            application.get_active_window().present()
            return
        window = Gtk.ApplicationWindow(application=application, title='Nuxel Home · Preview')
        window.set_default_size(360, 640)
        view = WebKit.WebView(network_session=WebKit.NetworkSession.new_ephemeral())
        view.get_settings().set_hardware_acceleration_policy(WebKit.HardwareAccelerationPolicy.NEVER)
        window.set_child(view)
        window.present()
        view.load_uri('http://%s:%d/pwa/nuxel-home/index.html' % server.server_address)

    app.connect('activate', activate)
    with ThreadingHTTPServer(('127.0.0.1', 0), Assets) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            return app.run(None)
        finally:
            server.shutdown()


if __name__ == '__main__':
    raise SystemExit(main())
