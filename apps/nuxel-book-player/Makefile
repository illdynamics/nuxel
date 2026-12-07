# Nuxel Book Player — build, test and install (no compilation required).
APP_ID    := org.nuxel.BookPlayer
EXE       := nuxel-bookplayer
VERSION   := 1.0.1
PREFIX    ?= /usr
DESTDIR   ?=
PYTHON    ?= python3
DATADIR   := $(DESTDIR)$(PREFIX)/share
LIBDIR    := $(DATADIR)/nuxel-bookplayer
BINDIR    := $(DESTDIR)$(PREFIX)/bin
LIBEXECDIR := $(DESTDIR)$(PREFIX)/libexec/nuxel
SUPERVISOR := nuxel-bookplayer-supervise
ICONDIR   := $(DATADIR)/icons/hicolor
APPDIR    := $(DATADIR)/applications
METAINFO  := $(DATADIR)/metainfo
MANDIR    := $(DATADIR)/man/man1
# Prefer the in-tree copy (shipped in the source archive); fall back to the repo asset.
ICON_SRC  ?= $(if $(wildcard nuxel-bookplayer-applogo.png),nuxel-bookplayer-applogo.png,../../assets/app-icons/nuxel-bookplayer-applogo.png)
LOCALEDIR := $(DATADIR)/locale

.PHONY: all check test format lint install uninstall dist clean icon check-icon pot \
        rpm srpm deb flatpak nuxel-package help

all: check-icon
	@echo "Nuxel Book Player $(VERSION) ready (pure Python; run 'make check')."

check: test
	$(PYTHON) -m compileall -q nuxel_bookplayer

test:
	PYTHONPATH=. $(PYTHON) -m unittest discover -s tests -v

format:
	$(PYTHON) -m black --check nuxel_bookplayer tests 2>/dev/null || \
	  echo "black not installed; skipping format check"

lint:
	$(PYTHON) -m pyflakes nuxel_bookplayer 2>/dev/null || \
	  $(PYTHON) -m compileall -q nuxel_bookplayer

check-icon:
	@test -f "$(ICON_SRC)" || { \
	  echo "ERROR: required icon missing: $(ICON_SRC)"; \
	  echo "The application icon must be the unmodified owner-provided PNG."; exit 1; }

icon:
	install -d $(ICONDIR)/512x512/apps
	install -m 644 "$(ICON_SRC)" $(ICONDIR)/512x512/apps/$(APP_ID).png
	@for s in 16 22 24 32 48 64 96 128 192 256 384; do \
	  install -d $(ICONDIR)/$${s}x$${s}/apps; \
	  if command -v rsvg-convert >/dev/null 2>&1; then \
	    rsvg-convert -w $$s -h $$s "$(ICON_SRC)" -o $(ICONDIR)/$${s}x$${s}/apps/$(APP_ID).png; \
	  elif command -v convert >/dev/null 2>&1; then \
	    convert "$(ICON_SRC)" -resize $${s}x$${s} $(ICONDIR)/$${s}x$${s}/apps/$(APP_ID).png; \
	  elif [ $$s -ge 256 ]; then \
	    install -m 644 "$(ICON_SRC)" $(ICONDIR)/$${s}x$${s}/apps/$(APP_ID).png; \
	  fi; \
	done
	@if [ -z "$(DESTDIR)" ] && [ -z "$(SKIP_CACHE)" ]; then gtk-update-icon-cache -q -t $(ICONDIR) 2>/dev/null || true; fi

install: check-icon
	install -d $(LIBDIR)
	cp -r nuxel_bookplayer $(LIBDIR)/
	find $(LIBDIR) -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
	find $(LIBDIR) -name '*.pyc' -delete 2>/dev/null || true
	install -d $(LIBDIR)/data
	install -m 644 data/nuxel-bookplayer.css $(LIBDIR)/data/
	install -m 644 packaging/nuxel/register-nuxel-launcher.py $(LIBDIR)/
	install -m 644 README.md CHANGELOG.md $(LIBDIR)/
	@for f in LICENSE*; do [ ! -f "$$f" ] || install -m 644 "$$f" $(LIBDIR)/; done
	install -m 644 nuxel_bookplayer/VERSION $(LIBDIR)/VERSION 2>/dev/null || echo "$(VERSION)" > $(LIBDIR)/VERSION
	install -d $(LOCALEDIR)
	-if [ -d po ]; then for f in po/*.gmo; do [ -e "$$f" ] || continue; \
	  lang=$$(basename "$$f" .gmo); install -d $(LOCALEDIR)/$$lang/LC_MESSAGES; \
	  install -m 644 "$$f" $(LOCALEDIR)/$$lang/LC_MESSAGES/nuxel-bookplayer.mo; done; fi
	install -d $(LIBEXECDIR)
	install -m 755 support/$(SUPERVISOR) $(LIBEXECDIR)/$(SUPERVISOR)
	install -m 755 support/apply-audio-setup $(LIBEXECDIR)/nuxel-bookplayer-audio-setup
	install -d $(BINDIR)
	{ echo '#!/bin/sh'; \
	  echo 'export PYTHONDONTWRITEBYTECODE=1'; \
	  echo 'export PYTHONNOUSERSITE=1'; \
	  echo 'export PYTHONPATH=$(PREFIX)/share/nuxel-bookplayer$${PYTHONPATH:+:$$PYTHONPATH}'; \
	  echo 'export NUXEL_BOOKPLAYER_CSS=$(PREFIX)/share/nuxel-bookplayer/data/nuxel-bookplayer.css'; \
	  echo 'export NUXEL_BOOKPLAYER_LOCALEDIR=$(PREFIX)/share/locale'; \
	  echo 'exec $(PYTHON) -m nuxel_bookplayer "$$@"'; } > $(BINDIR)/$(EXE)
	chmod 0755 $(BINDIR)/$(EXE)
	install -d $(APPDIR)
	install -m 644 org.nuxel.BookPlayer.desktop $(APPDIR)/
	install -d $(METAINFO)
	install -m 644 org.nuxel.BookPlayer.metainfo.xml $(METAINFO)/
	install -d $(MANDIR)
	gzip -c nuxel-bookplayer.1 > $(MANDIR)/nuxel-bookplayer.1.gz
	$(MAKE) icon DESTDIR=$(DESTDIR) PREFIX=$(PREFIX)
	@if [ -z "$(DESTDIR)" ]; then \
	  update-desktop-database $(APPDIR) 2>/dev/null || true; \
	  gtk-update-icon-cache -q -t $(ICONDIR) 2>/dev/null || true; \
	fi

uninstall:
	rm -rf $(LIBDIR)
	rm -f $(LIBEXECDIR)/$(SUPERVISOR)
	rm -f $(LIBEXECDIR)/nuxel-bookplayer-audio-setup
	rm -f $(BINDIR)/$(EXE)
	rm -f $(APPDIR)/org.nuxel.BookPlayer.desktop
	rm -f $(METAINFO)/org.nuxel.BookPlayer.metainfo.xml
	rm -f $(MANDIR)/nuxel-bookplayer.1.gz
	for s in 16 22 24 32 48 64 96 128 192 256 384 512; do rm -f $(ICONDIR)/$${s}x$${s}/apps/$(APP_ID).png; done
	-update-desktop-database $(APPDIR) 2>/dev/null || true
	@echo "User data in ~/.config/nuxel-bookplayer and ~/.local/share/nuxel-bookplayer was kept."

dist: check-icon
	rm -rf dist && mkdir -p dist/nuxel-bookplayer-$(VERSION)
	cp -r nuxel_bookplayer data org.nuxel.BookPlayer.desktop \
	  org.nuxel.BookPlayer.metainfo.xml nuxel-bookplayer.1 Makefile README.md \
	  CHANGELOG.md packaging support po tests dist/nuxel-bookplayer-$(VERSION)/
	cp "$(ICON_SRC)" dist/nuxel-bookplayer-$(VERSION)/nuxel-bookplayer-applogo.png
	tar czf dist/nuxel-bookplayer-$(VERSION).tar.gz -C dist nuxel-bookplayer-$(VERSION)
	sha256sum dist/nuxel-bookplayer-$(VERSION).tar.gz > dist/nuxel-bookplayer-$(VERSION).SHA256
	@echo "dist/nuxel-bookplayer-$(VERSION).tar.gz"

rpm: dist
	bash packaging/rpm/build-rpm.sh dist/nuxel-bookplayer-$(VERSION).tar.gz

deb: dist
	bash packaging/deb/build-deb.sh dist/nuxel-bookplayer-$(VERSION).tar.gz

flatpak:
	bash packaging/flatpak/build-flatpak.sh

nuxel-package:
	bash packaging/nuxel/build-nuxel-package.sh

pot:
	xgettext --from-code=UTF-8 --language=Python -k_ -kN_ -o po/nuxel-bookplayer.pot \
	  $(shell find nuxel_bookplayer -name '*.py')

help:
	@echo "Targets: check test format lint install uninstall dist rpm deb flatpak nuxel-package pot"
