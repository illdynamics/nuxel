from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src/impl-node.c')
s=p.read_text()
old='''static const struct spa_node_events node_events = {
	SPA_VERSION_NODE_EVENTS,
	.info = node_info,
	.port_info = node_port_info,
	.result = node_result,
	.event = node_event,
};

#define SYNC_CHECK'''
new='''static const struct spa_node_events node_events = {
	SPA_VERSION_NODE_EVENTS,
	.info = node_info,
	.port_info = node_port_info,
	.result = node_result,
	.event = node_event,
};

/* Forwarded through the impl-node hooks for the matched client-node module. */
void pwu_impl_node_emit_state(struct pw_impl_node *node, enum pw_node_state old,
		enum pw_node_state state, const char *error)
{
	if (node != NULL)
		pw_impl_node_emit_state_changed(node, old, state, error);
}
void pwu_impl_node_emit_info(struct pw_impl_node *node, const struct pw_node_info *info)
{
	if (node != NULL)
		pw_impl_node_emit_info_changed(node, info);
}
void pwu_impl_node_emit_port_info(struct pw_impl_node *node, struct pw_impl_port *port,
		const struct pw_port_info *info)
{
	if (node != NULL)
		pw_impl_node_emit_port_info_changed(node, port, info);
}

#define SYNC_CHECK'''
assert old in s
s=s.replace(old,new,1)
p.write_text(s)
