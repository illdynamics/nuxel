from pathlib import Path
import subprocess
R=Path('/root/cam-m12-final/solargeddon')
src=R/'src'
objdir=R/'build-tests'
# copy patched source files into a private source clone so build.ninja paths are isolated
import shutil
work=R/'src-work'
if work.exists(): shutil.rmtree(work)
shutil.copytree('/root/pw-fix/src-stock', work, symlinks=True)
for name in ('stream.c','impl-port.c','impl-node.c','impl-link.c'):
    shutil.copy2(src/name, work/'src/pipewire'/name)
# apply node fix
subprocess.run(['python3',str(R/'apply-node-fix.py')],check=True)
# patch the client-node module:
#  * add transport teardown handshake when remote proxy client's port is removed
#  * add matching public/private notification function called by impl-link
cn=work/'src/modules/module-client-node/client-node.c'
s=cn.read_text()
# include declaration of weak hook exported by libpipewire
needle='#include "client-node.h"\n'
rep='''#include "client-node.h"

/* Same-version internal hooks used after a remote endpoint has gone away. */
typedef struct pw_stream *(*pwu_get_stream_t)(struct pw_impl_node *);
extern struct pw_stream *pwu_impl_node_get_stream(struct pw_impl_node *) __attribute__((weak));
extern void pwu_stream_retire_busy(struct pw_stream *) __attribute__((weak));
extern void pwu_stream_mark_transport_orphaned(struct pw_stream *) __attribute__((weak));
extern void pwu_stream_clear_transport_orphaned(struct pw_stream *) __attribute__((weak));
static void pwu_retire_consumer_claim(struct pw_impl_node *node);
'''
assert needle in s
s=s.replace(needle,rep,1)
# after port_use_buffers succeeds, transport is active again: clear stale teardown
old='''	mix->n_buffers = n_buffers;

	return pw_client_node_resource_port_use_buffers(impl->resource,
'''
new='''	mix->n_buffers = n_buffers;

	if (n_buffers > 0 && direction == SPA_DIRECTION_OUTPUT && pwu_stream_clear_transport_orphaned != NULL) {
		struct pw_stream *st = pwu_impl_node_get_stream != NULL ? NULL : NULL;
		(void) st;
	}
	return pw_client_node_resource_port_use_buffers(impl->resource,
'''
# NOTE: actual node is impl->this.node; replace properly below
new='''	mix->n_buffers = n_buffers;

	if (n_buffers > 0 && direction == SPA_DIRECTION_OUTPUT && pwu_impl_node_get_stream != NULL &&
	    pwu_stream_clear_transport_orphaned != NULL) {
		struct pw_stream *st = pwu_impl_node_get_stream(impl->this.node);
		if (st != NULL)
			pwu_stream_clear_transport_orphaned(st);
	}

	return pw_client_node_resource_port_use_buffers(impl->resource,
'''
assert old in s
s=s.replace(old,new,1)
# define retirement function and invoke from clear_port when endpoint is gone.
old='''static void
clear_port(struct impl *impl, struct port *port)
{
	struct port *p = object;
'''
# actual text locate separately
needle='''static void
clear_port(struct impl *impl, struct port *port)
{
	spa_log_debug(impl->log, "%p: clear port %p", impl, port);

	do_update_port(impl, port,
		       PW_CLIENT_NODE_PORT_UPDATE_PARAMS |
		       PW_CLIENT_NODE_PORT_UPDATE_INFO, 0, NULL, NULL);

	pw_map_for_each(&port->mix, mix_clear_cb, impl);
	pw_map_clear(&port->mix);
	pw_map_init(&port->mix, 0, 2);

	pw_map_insert_at(&impl->ports[port->direction], port->id, NULL);

	if (!port->removed)
		spa_node_emit_port_info(&impl->hooks, port->direction, port->id, NULL);
}
'''
rep='''static void
pwu_port_retire(struct impl *impl, struct port *port)
{
	struct pw_stream *st;
	if (pwu_impl_node_get_stream == NULL || pwu_stream_retire_busy == NULL)
		return;
	st = pwu_impl_node_get_stream(impl->this.node);
	if (st != NULL)
		pwu_stream_retire_busy(st);
}

/* Signal the local stream object that the peer input endpoint is gone.
 * This runs only while the server is removing/replacing that input endpoint;
 * the stream's buffers have already been cleared and its IO detached. */
void pwu_stream_disconnect_notify(struct pw_impl_node *node)
{
	if (pwu_stream_mark_transport_orphaned == NULL)
		return;
	struct pw_stream *st = pwu_impl_node_get_stream != NULL ? pwu_impl_node_get_stream(node) : NULL;
	if (st != NULL)
		pwu_stream_mark_transport_orphaned(st);
}

static void
clear_port(struct impl *impl, struct port *port)
{
	spa_log_debug(impl->log, "%p: clear port %p", impl, port);

	do_update_port(impl, port,
		       PW_CLIENT_NODE_PORT_UPDATE_PARAMS |
		       PW_CLIENT_NODE_PORT_UPDATE_INFO, 0, NULL, NULL);

	pw_map_for_each(&port->mix, mix_clear_cb, impl);
	pw_map_clear(&port->mix);
	pw_map_init(&port->mix, 0, 2);

	/* This is the endpoint-gone point for a surviving local consumer. All
	 * buffers belonging to this consumer have just been unmapped. No live
	 * input endpoint remains on the server; retire only that stream's own
	 * outstanding busy claims before a subsequent renegotiation. */
	if (port->direction == SPA_DIRECTION_OUTPUT)
		pwu_port_retire(impl, port);

	pw_map_insert_at(&impl->ports[port->direction], port->id, NULL);

	if (!port->removed)
		spa_node_emit_port_info(&impl->hooks, port->direction, port->id, NULL);
}
'''
assert needle in s
s=s.replace(needle,rep,1)
# client-node resource destroy must also clear ports/mixes (client has gone)
needle='''	if (this->node)
		pw_impl_node_destroy(this->node);
}'''
rep='''	/* The remote client can vanish without a graceful remove_port. Its
	 * server-side endpoint and links are destroyed by pw_impl_node_destroy;
	 * ensure the stream-owned busy claims cannot outlive the peer endpoint. */
	if (this->node) {
		struct pw_impl_port *p, *tmp;
		struct impl *impl2 = SPA_CONTAINER_OF(this, struct impl, this);
		spa_list_for_each_safe(p, tmp, &this->node->output_ports, link)
			if (p->direction == SPA_DIRECTION_OUTPUT)
				pwu_port_retire(impl2, pw_impl_port_get_user_data(p));
		pw_impl_node_destroy(this->node);
	}
}'''
assert needle in s
s=s.replace(needle,rep,1)
# add getter for node's local stream in impl-node/private; define in stream.c
cn.write_text(s)
