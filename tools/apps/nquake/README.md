# nQuake on Nuxel

Install the Fedora 43 aarch64 nquake RPM (v0.2.1 or later) and zenity.
Run `sudo ./install.py` from this directory. The installer copies the RPM
artwork, registers a fixed launcher and sets a landscape default. It preserves
existing orientation preferences. Home reads the updated registry on refresh.

Copy your updated Quake III Arena baseq3 files (pak0.pk3 through pak8.pk3)
to `/home/nuxel/.local/share/nquake/baseq3/` as the nuxel user.
Run `nquake --check` as that user, then open nQuake in the drawer.

The launcher drops root privileges before accessing user files and starts
SDL in the existing Wayland session. It enables the Nuxel Panfrost Kbase
presentation path. A hidden GLES probe can pass without NUXEL_KBASE_WSI,
even when visible buffer submission stalls. Verify repeated swaps on device.
