from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
# local busy struct and cleanup additions
needle='''struct mix {
	struct spa_list link;
	struct pw_impl_port *port;
	struct pw_impl_port_mix mix;
	struct pw_array buffers;
};
'''
rep='''struct pwu_busy_claim {
	struct spa_meta_busy *busy;
};
struct mix {
	struct spa_list link;
	struct pw_impl_port *port;
	struct pw_impl_port_mix mix;
	struct pw_array buffers;
	struct pw_array busy_claims;
};
'''
assert needle in s
s=s.replace(needle,rep,1)
# initialize claims array
needle='''	pw_array_init(&mix->buffers, 32);
	pw_array_ensure_size(&mix->buffers, sizeof(struct buffer) * 64);
'''
rep='''	pw_array_init(&mix->buffers, 32);
	pw_array_ensure_size(&mix->buffers, sizeof(struct buffer) * 64);
	pw_array_init(&mix->busy_claims, 16);
	pw_array_ensure_size(&mix->busy_claims, sizeof(struct pwu_busy_claim) * 16);
'''
assert needle in s
s=s.replace(needle,rep,1)
# retire own stale busy claims right before clear/mapping a new buffer set
needle='''static int clear_buffers(struct node_data *data, struct mix *mix)
{
	struct pw_impl_port *port = mix->port;
'''
rep='''static void pwu_mix_retire_busy(struct node_data *data, struct mix *mix)
{
	struct pwu_busy_claim *c;
	uint32_t retired = 0;
	pw_array_for_each(c, &mix->busy_claims) {
		if (c->busy != NULL && c->busy->count > 0 && c->busy->count <= 2) {
			/* This exact consumer endpoint is being torn down/replaced.
			 * Only this stream's old-generation claim can be in this slot;
			 * clear it before the buffer mapping disappears. */
			__atomic_store_n(&c->busy->count, 0, __ATOMIC_RELEASE);
			retired++;
		}
	}
	fprintf(stderr, "PWU_BUSY_RETIRE node=%s mix=%u retired=%u\\n",
		data->node && data->node->name ? data->node->name : "?", mix->mix.id, retired);
	pw_array_clear(&mix->busy_claims);
}

static int clear_buffers(struct node_data *data, struct mix *mix)
{
	struct pw_impl_port *port = mix->port;
'''
assert needle in s
s=s.replace(needle,rep,1)
# call retire at beginning of clear_buffers
needle='''	fprintf(stderr, "PWU_CLR node=%s dir=%d port=%u mix=%u n=%zd\\n",
		nd && nd->name ? nd->name : "?", port ? port->direction : -1,
		port ? port->port_id : 999, mix ? mix->mix.id : 999,
		pw_array_get_len(&mix->buffers, struct buffer));
'''
rep='''	fprintf(stderr, "PWU_CLR node=%s dir=%d port=%u mix=%u n=%zd\\n",
		nd && nd->name ? nd->name : "?", port ? port->direction : -1,
		port ? port->port_id : 999, mix ? mix->mix.id : 999,
		pw_array_get_len(&mix->buffers, struct buffer));
	if (port && port->direction == SPA_DIRECTION_OUTPUT)
		pwu_mix_retire_busy(data, mix);
'''
assert needle in s
s=s.replace(needle,rep,1)
# on mapping new descriptor, derive busy address using server memmap ptr and SPA meta offset
needle='''		for (j = 0; j < b->n_metas; j++) {
			struct spa_meta *m = &b->metas[j];
			memcpy(m, &buffers[i].buffer->metas[j], sizeof(struct spa_meta));
			m->data = SPA_PTROFF(mm->ptr, offset, void);
			offset += SPA_ROUND_UP_N(m->size, 8);
		}
'''
rep='''		for (j = 0; j < b->n_metas; j++) {
			struct spa_meta *m = &b->metas[j];
			memcpy(m, &buffers[i].buffer->metas[j], sizeof(struct spa_meta));
			m->data = SPA_PTROFF(mm->ptr, offset, void);
			if (m->type == SPA_META_Busy && m->size >= sizeof(struct spa_meta_busy)) {
				struct pwu_busy_claim *claim = pw_array_add(&mix->busy_claims, sizeof(*claim));
				if (claim) claim->busy = (struct spa_meta_busy*)m->data;
			}
			offset += SPA_ROUND_UP_N(m->size, 8);
		}
'''
assert needle in s
s=s.replace(needle,rep,1)
# clear busy_claims on full mix clear
needle='''	clear_buffers(data, mix);
	pw_array_clear(&mix->buffers);
'''
rep='''	clear_buffers(data, mix);
	pw_array_clear(&mix->buffers);
	pw_array_clear(&mix->busy_claims);
'''
# there are two occurrences; first is clear_mix. Replace first only.
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
