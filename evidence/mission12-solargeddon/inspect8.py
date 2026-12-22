from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
needle='''static void client_node_removed(void *_data)
{
	struct node_data *data = _data;
	struct pw_impl_node *node = data->node;
	pw_log_debug("%p: removed", data);

	spa_hook_remove(&data->proxy_client_node_listener);
	spa_hook_remove(&data->client_node_listener);

	if (node) {
'''
rep='''static void client_node_removed(void *_data)
{
	struct node_data *data = _data;
	struct pw_impl_node *node = data->node;
	pw_log_debug("%p: removed", data);
	fprintf(stderr, "REMOTE_NODE_REMOVED node=%s ptr=%p\\n", node&&node->name?node->name:"?",(void*)node);

	spa_hook_remove(&data->proxy_client_node_listener);
	spa_hook_remove(&data->client_node_listener);

	if (node) {
'''
assert needle in s
s=s.replace(needle,rep,1)
# log port set mix info
needle='''	pw_log_debug("%p: %d:%d:%d peer:%d", data, direction, port_id, mix_id, peer_id);

	mix = find_mix(data, direction, port_id, mix_id);
'''
rep='''	pw_log_debug("%p: %d:%d:%d peer:%d", data, direction, port_id, mix_id, peer_id);
	fprintf(stderr, "REMOTE_MIX_INFO node=%s dir=%d port=%u mix=%u peer=%u\\n",
		data->node && data->node->name ? data->node->name : "?", direction, port_id, mix_id, peer_id);

	mix = find_mix(data, direction, port_id, mix_id);
'''
assert needle in s
s=s.replace(needle,rep,1)
# log set activation removal
needle='''	} else {
		link = find_activation(&data->links, node_id);
'''
rep='''	} else {
		fprintf(stderr, "REMOTE_ACT_REMOVE node=%s target=%u\\n", node&&node->name?node->name:"?",node_id);
		link = find_activation(&data->links, node_id);
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
