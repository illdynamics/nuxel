/nuxel/tools/s10plus/a33/nuxel-libinput-path.c: In function 'retry_tick':
/nuxel/tools/s10plus/a33/nuxel-libinput-path.c:1060:36: warning: '%s' directive output may be truncated writing up to 1407 bytes into a region of size 64 [-Wformat-truncation=]
 1060 |       snprintf(due[n], NAME_MAX_, "%s", g_retry[i].name);
      |                                    ^~
/nuxel/tools/s10plus/a33/nuxel-libinput-path.c:1060:7: note: 'snprintf' output between 1 and 1408 bytes into a destination of size 64
 1060 |       snprintf(due[n], NAME_MAX_, "%s", g_retry[i].name);
      |       ^~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
b9b68a5cb805fed9586405b3839eb0cce402d8703c992a08ac9ae961383c7f31  /tmp/nuxel-current-userspace/nuxel-wl-fb
937d78e0d4f7e145dc2baf7b7eb9524d495beb36ceb7ed18d6e8490a37c54058  /tmp/nuxel-current-userspace/nuxel-wl-snapshot
d308b72f821b0660670b04d4f98838991720d2e76e9da9fe161be2f80da69155  /tmp/nuxel-current-userspace/nuxel-screenshot
df9fd3e2946cff6145fb66ef8897b1bfd8d130305530be9867c96edecad71bc5  /tmp/nuxel-current-userspace/nuxel-pwa-host
573955c4359e0d2c59534bd0f7af0e6a061b89985b82948bd8f2f11e0cb17f2f  /tmp/nuxel-current-userspace/nuxel-button-manager
06bfc7ee3518a0b83be45b351729156af9a470a1ddf9141337634521e6fa3814  /tmp/nuxel-current-userspace/nuxel-soundctl
220e9d5f77aaa59e3925a0851c162df90bc5d2039eaf70186abe07a957623189  /tmp/nuxel-current-userspace/libnuxel-libinput-path.so
7119d7217e6eeb981315e3563dc18d4b132de57d79c511b9d6714b6d7f6e25ed  /tmp/nuxel-current-userspace/nuxel-metricsd
93164f34bd739e17694add50fbe25035ebba59655a278f16c1a67368c5d6ca81  /tmp/nuxel-current-userspace/nuxel-navdock
67bfb2d077c9037c3eb816740bc099e5c0a63c3d80ef9127fc9d2f0882c607bd  /tmp/nuxel-current-userspace/nuxel-osd
1a89a9099fe45ee5bef6192d59e947d0a7a6905c4d268efd61cd5bb38d3083a1  /tmp/nuxel-current-userspace/nuxel-foreign-toplevel
[nuxel] preload cinema asset sha256 OK: b059f121e62b167fde8664e24c879ca443df8740d95441e7948abdbcc6cdbbf1
Package libpulse-simple was not found in the pkg-config search path.
Perhaps you should add the directory containing `libpulse-simple.pc'
to the PKG_CONFIG_PATH environment variable
Package 'libpulse-simple' not found
Package libpulse-simple was not found in the pkg-config search path.
Perhaps you should add the directory containing `libpulse-simple.pc'
to the PKG_CONFIG_PATH environment variable
Package 'libpulse-simple' not found
/nuxel/services/nuxel-incoming-call/incoming-call-watch.c:29:10: fatal error: gio/gio.h: No such file or directory
   29 | #include <gio/gio.h>
      |          ^~~~~~~~~~~
compilation terminated.
Error: Process completed with exit code 1.
