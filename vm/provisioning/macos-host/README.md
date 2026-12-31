# macOS host provisioning

These are observed package names only; do not run the install line during a rescue. Review current Homebrew and Apple security requirements before installing.

```sh
brew install lima qemu cmake ninja llvm dtc gcc aarch64-elf-gcc shellcheck
```

The host also has Docker 29.10.2 and Podman 6.2.1 clients. A clean Mac should install Xcode Command Line Tools and Python 3.11/3.12 before building native tooling. Exact guest SDKs and package versions are not recoverable without booting the stopped VMs.
