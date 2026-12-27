from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src/impl-link.c')
s=Path('/root/pw-fix/src-stock/src/pipewire/impl-link.c').read_text()
# declare private hooks used by same-version client-node module
needle='''#define MAX_HOPS	32
'''
insert='''#define MAX_HOPS	32

/* Internal same-version hooks for client endpoint teardown only. */
typedef void (*pwu_stream_disconnect_hook_t)(struct pw_impl_node *);
extern void pwu_stream_disconnect_notify(struct pw_impl_node *node) __attribute__((weak));
'''
assert needle in s
s=s.replace(needle,insert,1)
old='''	spa_list_remove(&this->input_link);
	pw_impl_port_emit_link_removed(this->input, this);

	pw_impl_port_recalc_latency(this->input);
	pw_impl_port_recalc_tag(this->input);
'''
new='''	spa_list_remove(&this->input_link);
	pw_impl_port_emit_link_removed(this->input, this);

	pw_impl_port_recalc_latency(this->input);
	pw_impl_port_recalc_tag(this->input);

	/* The input endpoint is going away before its peer client may reconnect.
	 * A local stream consumer must retire only its own prior-generation busy
	 * ownership after both data IO and buffers have been cleared below. */
	pw_impl_port_use_buffers(port, mix, 0, NULL, 0);
	port_set_io(this, this->input, SPA_IO_Buffers, NULL, 0, mix);
	if (pwu_stream_disconnect_notify != NULL)
		pwu_stream_disconnect_notify(port->node);
'''
assert old in s
s=s.replace(old,new,1)
# remove duplicated clear directly below to keep one clearing operation
old2='''	if ((res = port_set_io(this, this->input, SPA_IO_Buffers, NULL, 0, mix)) < 0)
		pw_log_warn("%p: port %p set_io error %s", this, port, spa_strerror(res));
	if ((res = pw_impl_port_use_buffers(port, mix, 0, NULL, 0)) < 0)
		pw_log_warn("%p: port %p clear error %s", this, port, spa_strerror(res));

	pw_impl_port_release_mix(port, mix);
'''
new2='''	pw_impl_port_release_mix(port, mix);
'''
assert old2 in s
s=s.replace(old2,new2,1)
p.write_text(s)
