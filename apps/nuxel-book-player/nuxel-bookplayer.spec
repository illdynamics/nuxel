Name: nuxel-bookplayer
Version: 0.1.0
Release: 1%{?dist}
Summary: Native GTK4 offline audiobook player
License: MIT
URL: https://github.com/illdynamics/nuxel
Source0: %{name}-%{version}.tar.gz
Source1: nuxel-bookplayer-applogo.png
BuildArch: noarch
BuildRequires: python3-devel
BuildRequires: make
Requires: python3-gobject
Requires: gtk4
Requires: gstreamer1
Requires: gstreamer1-plugins-base
Requires: gstreamer1-plugins-good

%description
Folder-based native Linux audiobook player with local SQLite progress.
Development candidate; not yet production-verified.

%prep
%setup -q

%build
%check
make check

%install
make install PREFIX=%{_prefix} DESTDIR=%{buildroot} ICON=%{SOURCE1}
install -m 644 register-nuxel-launcher.py %{buildroot}%{_datadir}/nuxel-bookplayer/
find %{buildroot}%{_datadir}/nuxel-bookplayer -name __pycache__ -type d -exec rm -rf {} +

%files
%{_bindir}/nuxel-bookplayer
%{_datadir}/nuxel-bookplayer
%{_datadir}/applications/org.nuxel.BookPlayer.desktop
%{_datadir}/metainfo/org.nuxel.BookPlayer.metainfo.xml
%{_datadir}/icons/hicolor/512x512/apps/org.nuxel.BookPlayer.png
