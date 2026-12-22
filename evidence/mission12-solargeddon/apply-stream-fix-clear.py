from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
needle='''	impl->n_buffers = 0;
	impl->busy_overflow = 0;
	if (impl->direction == SPA_DIRECTION_INPUT) {
		struct buffer *b;

		while ((b = queue_pop(impl, &impl->dequeued))) {
			if (b->busy)
				SPA_ATOMIC_DEC(b->busy->count);
		}
	} else {
'''
rep='''	/* A consumer stream is the sole owner of its input claims on the
	 * exported buffer set. Buffer removal/unmapping is the retirement point
	 * for this old generation; no live application can still own these
	 * descriptors after the endpoint's removal callback has run. */
	if (impl->direction == SPA_DIRECTION_INPUT) {
		for (i = 0; i < impl->n_buffers; i++) {
			struct buffer *b = &impl->buffers[i];
			if (b->busy && SPA_ATOMIC_LOAD(b->busy->count) > 0)
				SPA_ATOMIC_STORE(b->busy->count, 0);
		}
	}
	impl->n_buffers = 0;
	impl->busy_overflow = 0;
	if (impl->direction == SPA_DIRECTION_INPUT) {
		/* Preserve queue accounting; explicit retirement above covers any
		 * application-held slot not sitting in the dequeued ring. */
		struct buffer *b;

		while ((b = queue_pop(impl, &impl->dequeued))) {
			if (b->busy && SPA_ATOMIC_LOAD(b->busy->count) > 0)
				SPA_ATOMIC_DEC(b->busy->count);
		}
	} else {
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
