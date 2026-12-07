Name:           nuxel-bookplayer
Version:        1.0.1
Release:        1%{?dist}
Summary:        Native, privacy-friendly audiobook player
License:        MIT
URL:            https://github.com/illdynamics/nuxel
Source0:        %{name}-%{version}.tar.gz
Source1:        org.nuxel.BookPlayer.png
BuildArch:      noarch
Requires:       python3-gobject
Requires:       gtk4
Requires:       libadwaita
Requires:       gstreamer1
# scaletempo, equalizer-nbands, audioamplify, audiodynamic, audiopanorama,
# audiocheblimit live in gstreamer1-plugins-base.
Requires:       gstreamer1-plugins-base
# MP3 (mpg123), Vorbis, Opus, FLAC, FAAD and Qt/MP4 demuxers.
Requires:       gstreamer1-plugins-good
Requires:       gstreamer1-plugins-good-extras
Recommends:     gstreamer1-plugins-bad-free
Recommends:     gstreamer1-plugins-ugly-free
Recommends:     gstreamer1-libav
Recommends:     pulseaudio-utils
Requires:       glib2
Requires:       sqlite-libs
# The supervisor re-publishes the audio session's Pulse socket when it is absent.
Requires:       sudo
Requires:       acl

%description
Nuxel Book Player is a native GTK4 audiobook player for Linux smartphones and
desktops. It works with folder-based audiobook libraries, remembers the exact
listening position of every audiobook, provides smart rewind, pitch-preserving
playback speed, audio enhancement, a sleep timer, bookmarks, characters, notes,
history, statistics, a queue, MPRIS2 media integration and backup/restore. It
works completely offline: no account, telemetry or cloud service is required.

%prep
%setup -q

%build
# Pure Python application; nothing to compile.

%install
make install DESTDIR=%{buildroot} PREFIX=%{_prefix} PYTHON=%{__python3}
install -d %{buildroot}%{_datadir}/icons/hicolor/512x512/apps
install -m 644 %{SOURCE1} %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/org.nuxel.BookPlayer.png

%post
rm -rf %{_datadir}/nuxel-bookplayer/nuxel_bookplayer/__pycache__ 2>/dev/null || :
gtk-update-icon-cache -q -t %{_datadir}/icons/hicolor 2>/dev/null || :
update-desktop-database -q %{_datadir}/applications 2>/dev/null || :

%postun
gtk-update-icon-cache -q -t %{_datadir}/icons/hicolor 2>/dev/null || :
update-desktop-database -q %{_datadir}/applications 2>/dev/null || :

%files
%{_datadir}/nuxel-bookplayer
%{_bindir}/nuxel-bookplayer
%{_libexecdir}/nuxel/nuxel-bookplayer-supervise
%{_libexecdir}/nuxel/nuxel-bookplayer-audio-setup
%{_datadir}/applications/org.nuxel.BookPlayer.desktop
%{_datadir}/metainfo/org.nuxel.BookPlayer.metainfo.xml
%{_mandir}/man1/nuxel-bookplayer.1.gz
%{_datadir}/icons/hicolor/*/apps/org.nuxel.BookPlayer.png
%{_datadir}/locale/*/LC_MESSAGES/nuxel-bookplayer.mo

%changelog
* Mon Dec 07 2026 Nuxel <nuxel@nuxel.dev> - 1.0.1-1
- First-open playback, rescan safety, CLI validation and telephony interruption fixes.

* Mon Dec 07 2026 Nuxel <nuxel@nuxel.dev> - 1.0.0-1
- Initial production release.
