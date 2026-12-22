from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
# after process call, always set io NEED_DATA and recycle exactly one buffer so server sends another promptly
needle='''	if (!queue_is_empty(impl, &impl->dequeued))
		call_process(impl);

	if (io->status != SPA_STATUS_NEED_DATA || io->buffer_id == SPA_ID_INVALID) {
'''
rep='''	if (!queue_is_empty(impl, &impl->dequeued))
		call_process(impl);

	/* If the application kept the buffer, tell the server immediately that
	 * another slot is needed; this is the ordinary pull protocol and avoids
	 * losing a whole graph cycle after each reconnect. */
	if ((io->status != SPA_STATUS_NEED_DATA || io->buffer_id == SPA_ID_INVALID) &&
	    (b = queue_pop(impl, &impl->queued))) {
		io->buffer_id = b->id;
		io->status = SPA_STATUS_NEED_DATA;
	} else if (io->status != SPA_STATUS_NEED_DATA || io->buffer_id == SPA_ID_INVALID) {
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
