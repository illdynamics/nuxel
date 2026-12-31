# nuxel-ofono-bridge — host or aarch64 build of the oFono facade for radiod.
# The binary has no runtime dependency beyond glib/gio.
CC      ?= gcc
CFLAGS  ?= -O2 -Wall -Wextra -Werror -std=gnu11
PKGS    := gio-2.0 glib-2.0
GIO_CFLAGS := $(shell pkg-config --cflags $(PKGS))
GIO_LIBS   := $(shell pkg-config --libs $(PKGS))

nuxel-ofono-bridge: nuxel-ofono-bridge.c ../nuxel-radio-bridge/ear-gui.h
	$(CC) $(CFLAGS) $(GIO_CFLAGS) -o $@ $< $(GIO_LIBS)

install: nuxel-ofono-bridge
	install -D -m 0755 nuxel-ofono-bridge $(DESTDIR)/usr/libexec/nuxel/nuxel-ofono-bridge
	install -D -m 0644 systemd/nuxel-ofono-bridge.service $(DESTDIR)/etc/systemd/system/nuxel-ofono-bridge.service
	install -D -m 0644 dbus/org.ofono.conf $(DESTDIR)/etc/dbus-1/system.d/org.ofono.conf

uninstall:
	rm -f $(DESTDIR)/usr/libexec/nuxel/nuxel-ofono-bridge \
	      $(DESTDIR)/etc/systemd/system/nuxel-ofono-bridge.service \
	      $(DESTDIR)/etc/dbus-1/system.d/org.ofono.conf

clean:
	rm -f nuxel-ofono-bridge

.PHONY: install uninstall clean
