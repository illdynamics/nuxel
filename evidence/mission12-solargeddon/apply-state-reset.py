from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
# Mark transport as orphaned after peer endpoint is gone
needle='''			/* The previous consumer endpoint is gone and this same stream
			 * is being renegotiated. Reclaim only claims belonging to this
			 * dead transport generation; no stream can then be reading the
			 * shared slot through the retired endpoint. */
			SPA_ATOMIC_STORE(b->busy->count, 0);
			impl->transport_orphaned = 0;
'''
rep='''			/* The previous consumer endpoint is gone and this same stream
			 * is being renegotiated. Reclaim only claims belonging to this
			 * dead transport generation; no stream can then be reading the
			 * shared slot through the retired endpoint. */
			SPA_ATOMIC_STORE(b->busy->count, 0);
			impl->transport_orphaned = 0;
			/* Reset this stream's IO slot as well. The old server-side link
			 * wrote HAVE_DATA into the shared slot; without this a new
			 * consumer's process callback can be suppressed forever. */
			if (impl->io != NULL) {
				impl->io->status = SPA_STATUS_NEED_DATA;
				impl->io->buffer_id = SPA_ID_INVALID;
			}
'''
assert needle in s
s=s.replace(needle,rep,1)
# Also re-arm on peer endpoint loss in current stream - mark state for resume
needle='''void pwu_stream_disconnect_notify(struct pw_impl_node *node)
'''
if needle in s:
    pass
# In mark_transport_orphaned reset io too (must only happen after link gone)
needle='''	if (stream != NULL && impl->direction == SPA_DIRECTION_INPUT)
		impl->transport_orphaned = 1;
'''
rep='''	if (stream != NULL && impl->direction == SPA_DIRECTION_INPUT) {
		impl->transport_orphaned = 1;
		if (impl->io != NULL) {
			impl->io->status = SPA_STATUS_NEED_DATA;
			impl->io->buffer_id = SPA_ID_INVALID;
		}
	}
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
