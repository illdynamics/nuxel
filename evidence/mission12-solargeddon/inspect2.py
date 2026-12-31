from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
needle='''static int clear_buffers(struct node_data *data, struct mix *mix)
{
	struct pw_impl_port *port = mix->port;
        struct buffer *b;
	int res;

        pw_log_debug("port %p: clear %zd buffers mix:%d", port,
'''
rep='''static int clear_buffers(struct node_data *data, struct mix *mix)
{
	struct pw_impl_port *port = mix->port;
        struct buffer *b;
	int res;

	{
		struct pw_impl_node *nd = port ? port->node : NULL;
		fprintf(stderr, "PWU_CLR node=%s dir=%d port=%u mix=%u n=%zd\\n",
			nd && nd->name ? nd->name : "?", port ? port->direction : -1,
			port ? port->port_id : 999, mix ? mix->mix.id : 999,
			pw_array_get_len(&mix->buffers, struct buffer));
	}
        pw_log_debug("port %p: clear %zd buffers mix:%d", port,
'''
assert needle in s
s=s.replace(needle,rep,1)
# add stdio include
if '#include <stdio.h>' not in s:
 s='#include <stdio.h>\n'+s
p.write_text(s)
