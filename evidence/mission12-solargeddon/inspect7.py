from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/impl-port.c')
s=p.read_text()
needle='''	if (port->mix != NULL && port->mix != node) {
'''
rep='''	fprintf(stderr, "PORT_SET_MIX node=%s port=%u oldmix=%p node=%p\\n",
		port->node && port->node->name ? port->node->name : "?",
		port->port_id, (void*)port->mix, (void*)node);
	if (port->mix != NULL && port->mix != node) {
'''
assert needle in s
s=s.replace(needle,rep,1)
# log release mix
needle='''	int res = 0;
	uint32_t port_id = mix->port.port_id;

	pw_map_remove(&port->mix_port_map, port_id);
'''
rep='''	int res = 0;
	uint32_t port_id = mix->port.port_id;
	fprintf(stderr, "PORT_RELEASE_MIX node=%s port=%u mix=%u n_before=%u\\n",
		port->node && port->node->name ? port->node->name : "?", port->port_id, port_id, port->n_mix);

	pw_map_remove(&port->mix_port_map, port_id);
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
