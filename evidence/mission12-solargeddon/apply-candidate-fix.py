from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
# reset all IO on input buffer clear
needle='''	if (impl->direction == SPA_DIRECTION_INPUT) {
		for (i = 0; i < impl->n_buffers; i++) {
			struct buffer *b = &impl->buffers[i];
			if (b->busy && SPA_ATOMIC_LOAD(b->busy->count) > 0)
				SPA_ATOMIC_STORE(b->busy->count, 0);
		}
	}
'''
rep='''	if (impl->direction == SPA_DIRECTION_INPUT) {
		for (i = 0; i < impl->n_buffers; i++) {
			struct buffer *b = &impl->buffers[i];
			if (b->busy && SPA_ATOMIC_LOAD(b->busy->count) > 0)
				SPA_ATOMIC_STORE(b->busy->count, 0);
		}
		if (impl->io != NULL) {
			impl->io->status = SPA_STATUS_NEED_DATA;
			impl->io->buffer_id = SPA_ID_INVALID;
		}
	}
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
