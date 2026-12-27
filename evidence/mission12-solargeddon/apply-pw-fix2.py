from pathlib import Path
# server remote-node: mark local consumer stream when its peer endpoint/link disappears
p=Path('/root/cam-m12-final/solargeddon/src/impl-node.c')
s=p.read_text()
needle='''static const struct spa_node_events node_events = {
'''
insert='''/* A PipeWire stream stores its internal SPA node in pw_impl_node::node.
 * This private symbol is used only by the matched client-node module. */
#define PWU_EXPORT __attribute__((visibility("default")))
PWU_EXPORT struct spa_node *pwu_impl_node_get_spa_node(struct pw_impl_node *node)
{
	return node ? node->node : NULL;
}

static const struct spa_node_events node_events = {
'''
assert needle in s
s=s.replace(needle,insert,1)
p.write_text(s)

# server-side proxy lifecycle: on link loss / destroy, call stream's own
# transport-orphan mark if the endpoint belongs to a local pw_stream.
p=Path('/root/cam-m12-final/solargeddon/src/impl-port.c')
s=p.read_text()
needle='''static int port_set_io(void *object,
'''
insert='''#define PWU_EXPORT __attribute__((visibility("default")))
PWU_EXPORT struct pw_impl_node *pwu_port_get_node(struct pw_impl_port *port)
{
	return port ? port->node : NULL;
}

static int port_set_io(void *object,
'''
assert needle in s
s=s.replace(needle,insert,1)
p.write_text(s)
