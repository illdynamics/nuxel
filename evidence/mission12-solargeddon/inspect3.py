from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/client-node.c')
s=p.read_text()
# log in retire and clear port to see exact order/count and stream lookup result
needle='''	pw_map_for_each(&port->mix, mix_clear_cb, impl);
	pw_map_clear(&port->mix);
	pw_map_init(&port->mix, 0, 2);

	/* This is the endpoint-gone point for a surviving local consumer. All
'''
rep='''	pw_map_for_each(&port->mix, mix_clear_cb, impl);
	fprintf(stderr, "PWU_CLEAR impl=%p node=%s dir=%d port=%u mixes=%u resource=%p\\n",
		(void*)impl, impl->this.node && impl->this.node->name ? impl->this.node->name : "?",
		port->direction, port->id, port->mix.n_allocated, (void*)impl->resource);
	pw_map_clear(&port->mix);
	pw_map_init(&port->mix, 0, 2);

	/* This is the endpoint-gone point for a surviving local consumer. All
'''
assert needle in s
s=s.replace(needle,rep,1)
needle='''	st = pwu_impl_node_get_stream(impl->this.node);
	if (st != NULL)
		pwu_stream_retire_busy(st);
'''
rep='''	st = pwu_impl_node_get_stream(impl->this.node);
	fprintf(stderr, "PWU_RETIRE impl=%p node=%s stream=%p\\n", (void*)impl,
		impl->this.node && impl->this.node->name ? impl->this.node->name : "?",
		(void*)st);
	if (st != NULL)
		pwu_stream_retire_busy(st);
'''
assert needle in s
s=s.replace(needle,rep,1)
# resource destroy logging
needle='''	if (this->node) {
		struct pw_impl_port *p, *tmp;
'''
rep='''	if (this->node) {
		struct pw_impl_port *p, *tmp;
		fprintf(stderr, "PWU_RESOURCE_DESTROY impl=%p node=%s\\n", (void*)impl,
			this->node && this->node->name ? this->node->name : "?");
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
