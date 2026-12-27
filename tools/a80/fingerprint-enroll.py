#!/usr/bin/env python3
"""Read-only migration notice for the retired simulated enrollment tool."""
import sys

def main():
    print("REFUSED: touchscreen edge events are not fingerprint enrollment. "
          "A verified native TEE adapter is required. Use Settings for status "
          "and retain your PIN fallback. No biometric state was changed.",
          file=sys.stderr)
    return 2

if __name__ == "__main__":
    sys.exit(main())
