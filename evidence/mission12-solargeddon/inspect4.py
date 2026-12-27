from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/client-node.c')
s=p.read_text()
# log every port_use_buffers on the server endpoint and resulting state
needle='''	mix->n_buffers = n_buffers;

	if (n_buffers > 0 && direction == SPA_DIRECTION_OUTPUT && pwu_impl_node_get_stream != NULL &&
'''
rep='''	mix->n_buffers = n_buffers;
	fprintf(stderr, "PWU_USE impl=%p node=%s dir=%d port=%u mix=%u n=%u flags=%x\\n",
		(void*)impl, impl->this.node && impl->this.node->name ? impl->this.node->name : "?",
		direction, port_id, mix_id, n_buffers, flags);

	if (n_buffers > 0 && direction == SPA_DIRECTION_OUTPUT && pwu_impl_node_get_stream != NULL &&
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
