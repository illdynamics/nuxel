/* SPDX-License-Identifier: GPL-2.0-only
 * Minimal, self-contained SHA-256 (FIPS 180-4) for the biometric attestation
 * channel. No external crypto dependency: the preflight host builds with a
 * bare cc. Only HMAC-SHA256 is needed (HMAC over version || nonce || uid ||
 * matched), so we expose sha256() and hmac_sha256().
 */
#ifndef NUXEL_SHA256_H
#define NUXEL_SHA256_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Write a 32-byte SHA-256 digest of msg into out[32]. */
void nuxel_sha256(const uint8_t *msg, size_t len, uint8_t out[32]);

/* HMAC-SHA256(key, key_len, msg, len) -> out[32]. */
void nuxel_hmac_sha256(const uint8_t *key, size_t key_len,
                       const uint8_t *msg, size_t len,
                       uint8_t out[32]);

#ifdef __cplusplus
}
#endif

#endif /* NUXEL_SHA256_H */
