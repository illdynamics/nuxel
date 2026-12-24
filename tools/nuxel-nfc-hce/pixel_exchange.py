#!/usr/bin/env python3
"""Pixel HCE AID select + HMAC challenge/response proof (test fixture only)."""
from __future__ import annotations

import hashlib
import hmac
import secrets

AID = bytes.fromhex("F04E5558454C0001")
DISPLAY_TEXT = "HELLO PIXEL"
TEST_KEY = b"NUXEL-NFC-HCE-TEST-V1"
SELECT = bytes([0x00, 0xA4, 0x04, 0x00, len(AID)]) + AID + b"\x00"
SW_OK = b"\x90\x00"


def challenge(nonce: bytes | None = None) -> tuple[bytes, bytes]:
    nonce = secrets.token_bytes(16) if nonce is None else bytes(nonce)
    if len(nonce) != 16:
        raise ValueError("nonce must be 16 bytes")
    expected = hmac.new(TEST_KEY, nonce, hashlib.sha256).digest()[:16]
    apdu = bytes([0x80, 0x10, 0x00, 0x00, 0x10]) + nonce + b"\x00"
    return apdu, expected


def verify(response: bytes, expected: bytes) -> tuple[bool, str]:
    response = bytes(response or b"")
    if response == SW_OK:
        return False, "SELECT_ACK_WITHOUT_CHALLENGE_RESPONSE"
    if len(response) != 18:
        return False, "WRONG_RESPONSE_LENGTH"
    if response[-2:] != SW_OK:
        return False, "NON_SUCCESS_STATUS_%s" % response[-2:].hex().upper()
    if not hmac.compare_digest(response[:16], expected):
        return False, "HMAC_MISMATCH"
    return True, "MATCHED"
