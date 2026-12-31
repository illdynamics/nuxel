Two things to note:
1. Your local `main` is **19 commits behind `origin/main`** — the new branch started from local main, not the latest remote. Want me to fast-forward `main` and rebase `cs/sms-finalize` onto `origin/main`?
2. That old branch was ahead of origin by 88 commits, so its work isn't on remote yet.


yes please to above number 1.

also fix the github release workflow error:

Run # This is the hash-manifested userspace delta used for live
  # This is the hash-manifested userspace delta used for live
  # deployment. It is generated from the exact checkout being built so
  # the release contains the same PWA/bridge bytes that are running on
  # the phone, plus the current system-monitor and navigation fixes.
  payload="$PWD/build/out/s10plus/nuxel-v0.9.72-beta-live-userspace.tar.gz"
  python3 tools/s10plus/a43/package-live.py "$payload"
  python3 tools/s10plus/a43/verify-live.py "$payload"
  # Build candidate bytes against the checkout; physical parity is
  # enforced by publication, after candidate artifacts are available.
  python3 tools/release/verify-installed-image.py --source-only --runtime-payload "$payload"
  python3 tools/s10plus/a43/test-a43-source.py
  shell: /usr/bin/bash -e {0}
  env:
    NUXEL_DEVICE: s10plus
    NUXEL_S10PLUS_BOARD_REV: 26
    NUXEL_BUILD_JOBS: 6
Traceback (most recent call last):
  File "/home/runner/work/nuxel/nuxel/tools/s10plus/a43/package-live.py", line 301, in <module>
    assert source.is_file() and not source.is_symlink(), rel
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: tools/s10plus/fimc-capture/nuxel-fimc-capture
Error: Process completed with exit code 1.

then please check the sms flow I was just trying to login to a portal where I had to receive an SMS. first time it took about 10min before I actually got it. tried syncing as well but didnt get it. second time it works instantly though so not sure if it was on our side the delay. inspect it and fix anything you can find.

then version-bump to v0.9.73-beta and update the documentation and git add commit push that feature branch and please merge it to main via a PR and create that tag and trigger that github release workflow. do not keep monitoring it as it takes about 5h but just trigger it and tell me and then you are done.
