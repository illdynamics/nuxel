Name:           nuxel-amp
Version:        0.9.10
Release:        1%{?dist}
Summary:        Nuxel Amp — classic cyan native music player
License:        MIT
URL:            https://nuxel.dev
Source0:        %{name}-%{version}.tar.gz
Source1:        org.nuxel.Amp.png
BuildArch:      noarch
Requires:       python3-gobject
Requires:       gstreamer1-plugins-good
Requires:       gstreamer1-plugins-base
# The shared 0-250% gain model and limiter live in one system module.
Requires:       nuxel-media-volume
# On images without that package the RPM is still installable; the app then
# falls back to its own identical math (tests pin both).

%description
Native GTK4 classic-cyan audio player for Nuxel and Fedora.  v0.9.10-beta is
the APP-AMP-MULTIMEDIA-07 build: media volume up to 250%% behind a one-time
confirmation, +5%% steps in both directions, the level persisted across
reboots, a single 0-dB digital boost stage on the PipeWire sink, and jack
pause/resume (3.5 mm removal pauses, re-insertion resumes and re-asserts the
sink level).

%prep
%setup -q

%build
# Pure Python/noarch; nothing to compile.

%install
install -d %{buildroot}%{_datadir}/nuxel-amp
cp -r nuxelamp %{buildroot}%{_datadir}/nuxel-amp/
find %{buildroot}%{_datadir}/nuxel-amp -name '__pycache__' -type d -prune -exec rm -rf {} +
cp -r assets %{buildroot}%{_datadir}/nuxel-amp/
cp -r lockscreen %{buildroot}%{_datadir}/nuxel-amp/
install -m 644 CHANGELOG.md README.md nuxel.json.in %{buildroot}%{_datadir}/nuxel-amp/
install -m 644 register-nuxel-launcher.py VERSION %{buildroot}%{_datadir}/nuxel-amp/
install -d %{buildroot}%{_bindir}
printf '#!/bin/sh\nexport PYTHONDONTWRITEBYTECODE=1\nexport PYTHONPATH=%{_datadir}/nuxel-amp:/usr/lib/nuxel\nexport PYTHONNOUSERSITE=1\nexport NUXEL_AMP_ASSETS=%{_datadir}/nuxel-amp/assets\nexec /usr/bin/python3 -m nuxelamp.app "$@"\n' > %{buildroot}%{_bindir}/nuxel-amp
chmod 0755 %{buildroot}%{_bindir}/nuxel-amp
# Version probe used by the live verification scripts and the launcher.
install -m 0755 nuxel-amp-version %{buildroot}%{_bindir}/nuxel-amp-version
install -d %{buildroot}%{_datadir}/applications
install -m 644 org.nuxel.Amp.desktop %{buildroot}%{_datadir}/applications/
install -d %{buildroot}%{_datadir}/metainfo
install -m 644 org.nuxel.Amp.metainfo.xml %{buildroot}%{_datadir}/metainfo/

# App icon: the owner-provided ./assets/nuxel-amp-applogo.png, installed at the
# canonical hicolor sizes so the desktop, drawer and app switcher all use it.
install -d %{buildroot}%{_datadir}/icons/hicolor/512x512/apps
cp %{SOURCE1} %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/org.nuxel.Amp.png
# No pre-rendered size set is committed, so every %files icon entry must exist:
# fall back to the master logo for the sizes that have no dedicated render.
for size in 32 48 64 96 128 192 256; do
  install -d %{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps
  if [ -f assets/icons/org.nuxel.Amp-${size}.png ]; then
    install -m 644 assets/icons/org.nuxel.Amp-${size}.png %{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps/org.nuxel.Amp.png
  else
    install -m 644 %{SOURCE1} %{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps/org.nuxel.Amp.png
  fi
done

%post
# Never trust bytecode shipped from a build host: the launcher runs with
# PYTHONDONTWRITEBYTECODE=1 and a stale __pycache__ would shadow new sources.
rm -rf %{_datadir}/nuxel-amp/nuxelamp/__pycache__ 2>/dev/null || :

%files
%{_datadir}/nuxel-amp
%{_bindir}/nuxel-amp
%{_bindir}/nuxel-amp-version
%{_datadir}/applications/org.nuxel.Amp.desktop
%{_datadir}/metainfo/org.nuxel.Amp.metainfo.xml
%{_datadir}/icons/hicolor/512x512/apps/org.nuxel.Amp.png
%{_datadir}/icons/hicolor/32x32/apps/org.nuxel.Amp.png
%{_datadir}/icons/hicolor/48x48/apps/org.nuxel.Amp.png
%{_datadir}/icons/hicolor/64x64/apps/org.nuxel.Amp.png
%{_datadir}/icons/hicolor/96x96/apps/org.nuxel.Amp.png
%{_datadir}/icons/hicolor/128x128/apps/org.nuxel.Amp.png
%{_datadir}/icons/hicolor/192x192/apps/org.nuxel.Amp.png
%{_datadir}/icons/hicolor/256x256/apps/org.nuxel.Amp.png

%changelog
* Thu Dec 03 2026 Nuxel Amp maintainers <nuxel@nuxel.dev> - 0.9.10-1
- v0.9.10-beta: APP-AMP-MULTIMEDIA-07. One-time >100%% confirmation,
  +5%% steps to 200%%, persisted volume across reboot, single digital
  boost stage with a -2 ms look-ahead / -1 dBFS limiter, codec gain untouched.
