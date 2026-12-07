PREFIX ?= /usr
DESTDIR ?=
ICON ?= ../../assets/app-icons/nuxel-bookplayer-applogo.png
APP = org.nuxel.BookPlayer

.PHONY: test check install
test:
	python3 -m unittest discover -s tests -v
check: test
	python3 -m compileall -q bookplayer
install:
	test -s "$(ICON)" || { echo "Missing required icon: $(ICON)" >&2; exit 1; }
	install -d "$(DESTDIR)$(PREFIX)/share/nuxel-bookplayer/bookplayer" "$(DESTDIR)$(PREFIX)/bin" "$(DESTDIR)$(PREFIX)/share/applications" "$(DESTDIR)$(PREFIX)/share/metainfo" "$(DESTDIR)$(PREFIX)/share/icons/hicolor/512x512/apps"
	install -m 644 bookplayer/*.py "$(DESTDIR)$(PREFIX)/share/nuxel-bookplayer/bookplayer/"
	printf '%s\n' '#!/bin/sh' 'export PYTHONNOUSERSITE=1' 'export PYTHONPATH="$(PREFIX)/share/nuxel-bookplayer"' 'exec python3 -m bookplayer.app "$$@"' > "$(DESTDIR)$(PREFIX)/bin/nuxel-bookplayer"
	chmod 755 "$(DESTDIR)$(PREFIX)/bin/nuxel-bookplayer"
	install -m 644 $(APP).desktop "$(DESTDIR)$(PREFIX)/share/applications/"
	install -m 644 $(APP).metainfo.xml "$(DESTDIR)$(PREFIX)/share/metainfo/"
	install -m 644 "$(ICON)" "$(DESTDIR)$(PREFIX)/share/icons/hicolor/512x512/apps/$(APP).png"
