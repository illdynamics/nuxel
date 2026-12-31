# Firefox WebRTC core provenance (kept on target, not committed)

- Path on nuxel-s10: `/root/m23b-r5/ff-core.zst` (50,622,262 bytes, zstd)
- Original: `/var/lib/systemd/coredump/core.firefox.1000.59639f72d2634b3487e7bd6f82599edb.96254.1798569255000000.zst`
- Binary: `/usr/lib64/firefox/firefox` (Firefox 157.0.1, Fedora RPM)
- Signal: SIGSEGV via `mozalloc_abort` -> `WriteFatalLog`
- Fatal message: `video_capture_pipewire.cc:428 !race_checker428.RaceDetected()`
  in `webrtc::videocapturemodule::VideoCaptureModulePipeWire::OnStreamProcess`
- Backtrace frames 4-14 captured in session evidence; full core is large
  (~739 MB uncompressed) and intentionally left on-device.

SHA256 (on target /root/m23b-r5/SHA256SUMS):
- ff-core.zst: 4b943cb50290874b5367e0a75aa29591cda9fcc7bf7b1703ab0db9db8d749a13
- ff-rtc.log: 32b23ab0607be6d43c93a4ba9b13274d4250e5171a1d1b57cd6857ff2831e0ae
- chrome-rtc-final.log: e7bda202463fc295acce29baf90a943e9cc17608dcc956f2bc53325824880720
