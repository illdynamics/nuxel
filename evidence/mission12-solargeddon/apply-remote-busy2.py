from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
old='''struct mix {
	struct spa_list link;
	struct pw_impl_port *port;
	struct pw_impl_port_mix mix;
	struct pw_array buffers;
};
'''
new='''struct pwu_busy_claim { struct spa_meta_busy *busy; };
struct mix {
	struct spa_list link;
	struct pw_impl_port *port;
	struct pw_impl_port_mix mix;
	struct pw_array buffers;
	struct pw_array busy_claims;
};
'''
assert old in s; s=s.replace(old,new,1)
old='''	pw_array_init(&mix->buffers, 32);
	pw_array_ensure_size(&mix->buffers, sizeof(struct buffer) * 64);
'''
new='''	pw_array_init(&mix->buffers, 32);
	pw_array_ensure_size(&mix->buffers, sizeof(struct buffer) * 64);
	pw_array_init(&mix->busy_claims, 16);
	pw_array_ensure_size(&mix->busy_claims, sizeof(struct pwu_busy_claim) * 16);
'''
assert old in s; s=s.replace(old,new,1)
old='''static int clear_buffers(struct node_data *data, struct mix *mix)
{
	struct pw_impl_port *port = mix->port;
'''
new='''static void pwu_mix_retire_busy(struct node_data *data, struct mix *mix)
{
	struct pwu_busy_claim *c;
	uint32_t retired = 0;
	pw_array_for_each(c, &mix->busy_claims) {
		if (c->busy != NULL && __atomic_load_n(&c->busy->count, __ATOMIC_RELAXED) > 0 &&
		    __atomic_load_n(&c->busy->count, __ATOMIC_RELAXED) <= 2) {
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
assert old in s; s=s.replace(old,new,1)
old='''        pw_log_debug("port %p: clear %zd buffers mix:%d", port,
			pw_array_get_len(&mix->buffers, struct buffer),
			mix->mix.id);
'''
new='''	if (port && port->direction == SPA_DIRECTION_OUTPUT)
		pwu_mix_retire_busy(data, mix);
        pw_log_debug("port %p: clear %zd buffers mix:%d", port,
			pw_array_get_len(&mix->buffers, struct buffer),
			mix->mix.id);
'''
assert old in s; s=s.replace(old,new,1)
old='''		for (j = 0; j < b->n_metas; j++) {
			struct spa_meta *m = &b->metas[j];
			memcpy(m, &buffers[i].buffer->metas[j], sizeof(struct spa_meta));
			m->data = SPA_PTROFF(mm->ptr, offset, void);
			offset += SPA_ROUND_UP_N(m->size, 8);
		}
'''
new='''		for (j = 0; j < b->n_metas; j++) {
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
assert old in s; s=s.replace(old,new,1)
# clear_mix after clear_buffers clear busy_claims (already cleared in retire)
p.write_text(s)
