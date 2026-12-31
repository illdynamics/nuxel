/* SPDX-License-Identifier: MIT */
#ifndef WLR_BACKEND_NUXEL_DECON_H
#define WLR_BACKEND_NUXEL_DECON_H
#include <stdbool.h>
#include <stdint.h>
#include <wlr/backend.h>
struct wlr_output;
struct wlr_buffer;
struct wlr_backend *wlr_nuxel_decon_backend_create(struct wl_event_loop *loop);
bool wlr_output_is_nuxel_decon(struct wlr_output *output);
bool wlr_nuxel_decon_boot_pending(struct wlr_output *output);
/* Only for a composition containing the authenticated Home lock surface. */
bool wlr_nuxel_decon_authorize_boot(struct wlr_output *output,
    struct wlr_buffer *buffer, uint64_t generation);
/* Trusted compositor-only interfaces. A new generation immediately blanks and
 * invalidates pending authorization. Authorize only a buffer the compositor
 * has rendered completely with the current security policy. No Wayland client
 * can invoke these interfaces. Generation zero always fails closed. */
void wlr_nuxel_decon_set_generation(struct wlr_output *output, uint64_t generation);
bool wlr_nuxel_decon_authorize(struct wlr_output *output,
    struct wlr_buffer *buffer, uint64_t generation);
void wlr_nuxel_decon_set_power(struct wlr_output *output, bool enabled);
/* Prepare only compositor-owned output buffers before beginning the render
 * pass. Other consumers retain synchronous producer completion. */
bool wlr_nuxel_decon_prepare_buffer(struct wlr_output *output, struct wlr_buffer *buffer);
bool wlr_nuxel_decon_buffer_prepared(struct wlr_buffer *buffer);
/* Takes ownership of fd; -1 means the producer has completed synchronously. */
void wlr_nuxel_decon_buffer_ready(struct wlr_buffer *buffer, int fd);
#endif
