from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
needle='''#define MAX_BUFFERS	64
'''
rep='''#define MAX_BUFFERS	64

extern struct pw_stream *pwu_impl_node_get_stream(struct pw_impl_node *) __attribute__((weak));
extern void pwu_stream_mark_transport_orphaned(struct pw_stream *) __attribute__((weak));
static void pwu_remote_mark_orphan(struct pw_impl_node *node)
{
	struct pw_stream *st = NULL;
	if (pwu_impl_node_get_stream != NULL)
		st = pwu_impl_node_get_stream(node);
	if (st != NULL && pwu_stream_mark_transport_orphaned != NULL)
		pwu_stream_mark_transport_orphaned(st);
	fprintf(stderr, "REMOTE_ORPHAN node=%s stream=%p\\n",
		node && node->name ? node->name : "?", (void*)st);
}
'''
assert needle in s
s=s.replace(needle,rep,1)
needle='''	} else {
		fprintf(stderr, "REMOTE_ACT_REMOVE node=%s target=%u\\n", node&&node->name?node->name:"?",node_id);
		link = find_activation(&data->links, node_id);
'''
rep='''	} else {
		fprintf(stderr, "REMOTE_ACT_REMOVE node=%s target=%u\\n", node&&node->name?node->name:"?",node_id);
		pwu_remote_mark_orphan(node);
		link = find_activation(&data->links, node_id);
'''
assert needle in s
s=s.replace(needle,rep,1)
needle='''	pw_log_debug("%p: removed", data);
	fprintf(stderr, "REMOTE_NODE_REMOVED node=%s ptr=%p\\n", node&&node->name?node->name:"?",(void*)node);

	spa_hook_remove(&data->proxy_client_node_listener);
'''
rep='''	pw_log_debug("%p: removed", data);
	fprintf(stderr, "REMOTE_NODE_REMOVED node=%s ptr=%p\\n", node&&node->name?node->name:"?",(void*)node);
	pwu_remote_mark_orphan(node);

	spa_hook_remove(&data->proxy_client_node_listener);
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
