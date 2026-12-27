from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
# Add rate-gap repair for consumer stream: after each input dequeue, ensure the shared IO slot is re-armed
needle='''	if (!queue_is_empty(impl, &impl->dequeued))
		call_process(impl);

	if (io->status != SPA_STATUS_NEED_DATA || io->buffer_id == SPA_ID_INVALID) {
'''
rep='''	if (!queue_is_empty(impl, &impl->dequeued))
		call_process(impl);

	if (io->status != SPA_STATUS_NEED_DATA || io->buffer_id == SPA_ID_INVALID) {
'''
# no change currently; find likely bug: INPUT stream calls process before setting io NEED_DATA; at final it sets need_data but no trigger? inspect logic.
p.write_text(s)
