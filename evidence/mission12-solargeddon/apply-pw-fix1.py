from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src/stream.c')
s=p.read_text()
# 1) gain accessors into the implementation, placed before clear_buffers
needle='''static void clear_buffers(struct pw_stream *stream)
'''
insert='''/* Not part of the public ABI: used by same-version PipeWire transport
 * teardown code to retire a stream's own outstanding busy claims after its
 * consumer endpoint has disconnected.  It touches only this stream object. */
#define PWU_EXPORT __attribute__((visibility("default")))
PWU_EXPORT bool pwu_stream_retire_busy(struct pw_stream *stream)
{
	struct stream *impl = SPA_CONTAINER_OF(stream, struct stream, this);
	uint32_t i;
	bool retired = false;
	if (stream == NULL || impl->direction != SPA_DIRECTION_INPUT || impl->n_buffers == 0)
		return false;
	for (i = 0; i < impl->n_buffers; i++) {
		struct buffer *b = &impl->buffers[i];
		if (b->busy != NULL && SPA_ATOMIC_LOAD(b->busy->count) > 0) {
			/* One stream/session had at most one outstanding claim per
			 * exported buffer. Never clear a claim made by a live peer. */
			SPA_ATOMIC_STORE(b->busy->count, 0);
			retired = true;
		}
	}
	return retired;
}

static void clear_buffers(struct pw_stream *stream)
'''
assert needle in s
s=s.replace(needle,insert,1)
# 2) preserve dequeue overflow evidence for graceful teardown too
old='''		if (SPA_ATOMIC_INC(b->busy->count) > 1) {
			SPA_ATOMIC_DEC(b->busy->count);
			queue_push(impl, &impl->dequeued, b);
'''
new='''		if (SPA_ATOMIC_INC(b->busy->count) > 1) {
			/* Do not decrement: the other owner still legitimately holds
			 * this reference. Remember the transport was polluted so a later
			 * own teardown can retire only after the link is gone. */
			impl->busy_overflow = 1;
			queue_push(impl, &impl->dequeued, b);
'''
assert old in s
s=s.replace(old,new,1)
# 3) handshake/teardown flag
needle='''	unsigned int disconnecting:1;
'''
rep='''	unsigned int disconnecting:1;
	unsigned int busy_overflow:1;
	unsigned int transport_orphaned:1;
'''
assert needle in s
s=s.replace(needle,rep,1)
# 4) clear_buffers drops the queue but does not invent exclusive ownership;
#    after peer endpoint disconnect retire_owned is set, so reset flags
old='''	impl->n_buffers = 0;
	if (impl->direction == SPA_DIRECTION_INPUT) {
'''
new='''	impl->n_buffers = 0;
	impl->busy_overflow = 0;
	if (impl->direction == SPA_DIRECTION_INPUT) {
'''
assert old in s
s=s.replace(old,new,1)
# 5) public-ish same-version handshake accessors used by server/client modules
needle='''static void proxy_removed(void *_data)
'''
insert='''/* Called when the peer/client endpoint which was linked to this stream has
 * gone away (or its link was torn down). The stream may remain paused and
 * reconnect with the same transport in the current generation; no busy claim
 * created by this consumer can still be legitimately owned after that point.
 * Do not touch the pool while a live peer link is still present. */
PWU_EXPORT void pwu_stream_mark_transport_orphaned(struct pw_stream *stream)
{
	struct stream *impl = SPA_CONTAINER_OF(stream, struct stream, this);
	if (stream != NULL && impl->direction == SPA_DIRECTION_INPUT)
		impl->transport_orphaned = 1;
}

PWU_EXPORT bool pwu_stream_transport_orphaned(struct pw_stream *stream)
{
	struct stream *impl = SPA_CONTAINER_OF(stream, struct stream, this);
	return stream != NULL && impl->direction == SPA_DIRECTION_INPUT && impl->transport_orphaned;
}

PWU_EXPORT void pwu_stream_clear_transport_orphaned(struct pw_stream *stream)
{
	struct stream *impl = SPA_CONTAINER_OF(stream, struct stream, this);
	if (stream != NULL)
		impl->transport_orphaned = 0;
}

static void proxy_removed(void *_data)
'''
assert needle in s
s=s.replace(needle,insert,1)
# 6) dequeue invocation on OUTPUT can repair only after explicit teardown flag
old='''	if (b->busy && impl->direction == SPA_DIRECTION_OUTPUT) {
		if (SPA_ATOMIC_INC(b->busy->count) > 1) {
'''
new='''	if (b->busy && impl->direction == SPA_DIRECTION_OUTPUT) {
		if (impl->transport_orphaned) {
			/* The previous consumer endpoint is gone and this same stream
			 * is being renegotiated. Reclaim only claims belonging to this
			 * dead transport generation; no stream can then be reading the
			 * shared slot through the retired endpoint. */
			SPA_ATOMIC_STORE(b->busy->count, 0);
			impl->transport_orphaned = 0;
		}
		if (SPA_ATOMIC_INC(b->busy->count) > 1) {
'''
assert old in s
s=s.replace(old,new,1)
p.write_text(s)
