/* Pure ownership model; used by production and behavioral tests. */
#ifndef NUXEL_PRESENT_STATE_H
#define NUXEL_PRESENT_STATE_H
#include <stdbool.h>
#include <stdint.h>
enum slot_state { SLOT_FREE, SLOT_GPU_WRITING, SLOT_CANCELLED, SLOT_READY,
  SLOT_QUEUED, SLOT_DISPLAY_OWNED, SLOT_RETIRED, SLOT_QUARANTINED };
struct slot_lifecycle {
  enum slot_state state;
  uint64_t frame, lock_generation, wake_generation;
  bool producer_done, wl_released;
};
static inline bool slot_begin(struct slot_lifecycle *s, uint64_t frame,
    uint64_t lock, uint64_t wake) {
  if (s->state != SLOT_FREE) return false;
  *s = (struct slot_lifecycle){ .state = SLOT_GPU_WRITING, .frame = frame,
    .lock_generation = lock, .wake_generation = wake };
  return true;
}
static inline bool slot_produced(struct slot_lifecycle *s) {
  if (s->state != SLOT_GPU_WRITING) return false;
  s->producer_done = true; s->state = SLOT_READY; return true;
}
static inline bool slot_authorized(const struct slot_lifecycle *s,
    uint64_t lock, uint64_t wake) {
  return s->state == SLOT_READY && s->producer_done &&
    s->lock_generation == lock && s->wake_generation == wake;
}
static inline bool slot_submit(struct slot_lifecycle *s, uint64_t lock, uint64_t wake) {
  if (!slot_authorized(s, lock, wake)) return false;
  s->state = SLOT_QUEUED; return true;
}
/* A commit's retire fence releases the PREVIOUS front, never the new one.
 * Both the producer and compositor resource release must be complete too. */
static inline bool slot_retire(struct slot_lifecycle *next, struct slot_lifecycle *old,
    int fence_status) {
  if (fence_status != 1 || (next && next->state != SLOT_QUEUED) ||
      (old && old->state != SLOT_DISPLAY_OWNED)) return false;
  if (old) old->state = old->wl_released ? SLOT_FREE : SLOT_RETIRED;
  if (next) next->state = SLOT_DISPLAY_OWNED;
  return true;
}
static inline void slot_release(struct slot_lifecycle *s) {
  s->wl_released = true;
  if (s->state == SLOT_RETIRED) s->state = SLOT_FREE;
}
/* Cancellation completes only at an ordered compositor sync barrier, after
 * destruction of the capture. kbase render-pass completion is synchronous. */
static inline bool slot_cancel(struct slot_lifecycle *s) {
  if (s->state != SLOT_GPU_WRITING && s->state != SLOT_READY) return false;
  s->state = SLOT_CANCELLED; return true;
}
static inline bool slot_cancel_done(struct slot_lifecycle *s) {
  if (s->state != SLOT_CANCELLED) return false;
  s->producer_done = true; s->wl_released = true; s->state = SLOT_FREE; return true;
}
static inline bool slot_wake_confirmed(const struct slot_lifecycle *s,
    uint64_t lock, uint64_t wake, uint64_t first_frame) {
  return s && s->state == SLOT_DISPLAY_OWNED && s->producer_done &&
    s->frame >= first_frame && s->lock_generation == lock && s->wake_generation == wake;
}
#endif
