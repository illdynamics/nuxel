"""DLNA/UPnP renderer discovery and temporary scoped HTTP streaming.

Security model
--------------
* Discovery uses SSDP multicast M-SEARCH; no permanent listener.
* When casting, a random 32-byte token is generated and required in the URL.
* The HTTP server binds as chosen, serves *only* the single current audio file
  (and nothing else), supports Range requests and stops with the cast.
* No directory listing, no path traversal: the file descriptor is resolved
  once and only that exact file is streamed.
"""
import hashlib
import http.server
import os
import re
import secrets
import socket
import socketserver
import struct
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SSDP_ADDR = "239.255.255.250"
SSDP_PORT = 1900
SEARCH_TARGETS = ("urn:schemas-upnp-org:device:MediaRenderer:1",
                  "urn:schemas-upnp-org:service:AVTransport:1")

MIME = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".m4b": "audio/mp4",
        ".opus": "audio/ogg", ".ogg": "audio/ogg", ".flac": "audio/flac",
        ".wav": "audio/wav", ".aac": "audio/aac", ".aiff": "audio/aiff"}


def discover_renderers(timeout=3.0):
    """Return a list of dicts {name, location, type} from SSDP replies."""
    found = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    except OSError:
        pass
    for st in SEARCH_TARGETS:
        msg = ("M-SEARCH * HTTP/1.1\r\nHOST: %s:%d\r\nMAN: \"ssdp:discover\"\r\n"
               "MX: 2\r\nST: %s\r\n\r\n" % (SSDP_ADDR, SSDP_PORT, st)).encode()
        try:
            sock.sendto(msg, (SSDP_ADDR, SSDP_PORT))
        except OSError:
            pass
    deadline = time.time() + timeout
    sock.settimeout(0.5)
    while time.time() < deadline:
        try:
            data, addr = sock.recvfrom(65535)
        except socket.timeout:
            continue
        except OSError:
            break
        text = data.decode("utf-8", "replace")
        location = None
        for line in text.splitlines():
            m = re.match(r"(?i)location:\s*(\S+)", line)
            if m:
                location = m.group(1)
        if not location or location in found:
            continue
        name, dtype = _describe(location)
        found[location] = {"name": name or location, "location": location, "type": dtype}
    sock.close()
    return list(found.values())


def _describe(location):
    try:
        with urllib.request.urlopen(location, timeout=3) as resp:
            body = resp.read(200000)
        ns = {"d": "urn:schemas-upnp-org:device-1-0"}
        root = ET.fromstring(body)
        friendly = root.findtext(".//d:friendlyName", default="", namespaces=ns)
        dtype = root.findtext(".//d:deviceType", default="", namespaces=ns)
        return friendly, dtype
    except Exception:
        return "", ""


class _RangeHandler(http.server.BaseHTTPRequestHandler):
    server_version = "NuxelBookPlayer/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _authorized(self):
        token = self.path.split("?token=")[-1].split("&")[0]
        return secrets.compare_digest(token, self.server.token)

    def do_HEAD(self):
        self._serve(head=True)

    def do_GET(self):
        self._serve(head=False)

    def _serve(self, head=False):
        if not self._authorized():
            self.send_error(403, "Forbidden")
            return
        path = self.server.audio_path
        if not path or not os.path.isfile(path):
            self.send_error(404, "Not found")
            return
        size = os.path.getsize(path)
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                if m.group(1):
                    start = int(m.group(1))
                if m.group(2):
                    end = int(m.group(2))
                end = min(end, size - 1)
        length = max(0, end - start + 1)
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", MIME.get(Path(path).suffix.casefold(), "application/octet-stream"))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if head:
            return
        with open(path, "rb") as fh:
            fh.seek(start)
            remaining = length
            while remaining > 0:
                chunk = fh.read(min(65536, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    break
                remaining -= len(chunk)


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class Caster:
    def __init__(self, window):
        self.window = window
        self.device = None
        self.device_name = None
        self.server = None
        self.thread = None
        self.token = None
        self.active = False
        self.audio_path = None

    def _local_ip(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except OSError:
            return "127.0.0.1"

    def connect(self, device):
        self.disconnect()
        self.device = device
        self.device_name = device.get("name") or device.get("location")
        current = self.window.controller.current_file()
        if not current:
            raise RuntimeError("Open an audiobook before casting")
        self.audio_path = current.abs_path
        self.token = secrets.token_urlsafe(32)
        handler = _RangeHandler
        self.server = _Server(("0.0.0.0", 0), handler)
        self.server.token = self.token
        self.server.audio_path = self.audio_path
        port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        ip = self._local_ip()
        url = f"http://{ip}:{port}/stream?token={self.token}"
        self.url = url
        self.active = True
        # Best-effort AVTransport SetAVTransportURI if we can find it.
        threading.Thread(target=self._set_uri, args=(device, url), daemon=True).start()
        self.window.toast(f"Casting to {self.device_name}")
        return url

    def _set_uri(self, device, url):
        try:
            control = _find_avtransport(device.get("location"))
            if not control:
                return
            from xml.sax.saxutils import escape
            body = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/'
                    'soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
                    f'<s:Body><u:SetAVTransportURI xmlns:u="{control["service"]}">'
                    f'<InstanceID>0</InstanceID><CurrentURI>{escape(url)}</CurrentURI>'
                    '<CurrentURIMetaData></CurrentURIMetaData></u:SetAVTransportURI></s:Body>'
                    '</s:Envelope>')
            req = urllib.request.Request(control["control"], data=body.encode(),
                                         headers={"Content-Type": 'text/xml; charset="utf-8"',
                                                  "SOAPACTION": f'"{control["service"]}#SetAVTransportURI"'})
            urllib.request.urlopen(req, timeout=5).read()
        except Exception:
            pass

    def disconnect(self):
        if self.server:
            try:
                self.server.shutdown()
                self.server.server_close()
            except Exception:
                pass
        self.server = None
        self.active = False
        self.device = None


def _find_avtransport(location):
    try:
        with urllib.request.urlopen(location, timeout=3) as resp:
            body = resp.read(200000)
    except Exception:
        return None
    text = body.decode("utf-8", "replace")
    m = re.search(r"<service>.*?AVTransport.*?</service>", text, re.S)
    if not m:
        return None
    block = m.group(0)
    control = re.search(r"<controlURL>(.*?)</controlURL>", block)
    service = re.search(r"<serviceType>(.*?)</serviceType>", block)
    if not control:
        return None
    base = re.match(r"(https?://[^/]+)", location)
    path = control.group(1).strip()
    if not path.startswith("http"):
        path = (base.group(1) if base else "") + ("" if path.startswith("/") else "/") + path
    return {"control": path, "service": service.group(1) if service else ""}
