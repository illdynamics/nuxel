from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
# Log once whenever input stream buffers are bound/cleared, and busy values when bound.
needle='''	if ((res = pw_impl_port_use_buffers(mix->port, &mix->mix, flags, bufs, n_buffers)) < 0)
		goto error_exit_cleanup;
'''
rep='''	if ((res = pw_impl_port_use_buffers(mix->port, &mix->mix, flags, bufs, n_buffers)) < 0)
		goto error_exit_cleanup;
	{
		struct pw_impl_node *nd = mix->port->node;
		struct spa_node *sn = nd ? nd->node : NULL;
		const char *nm = nd && nd->name ? nd->name : "?";
		if (n_buffers > 0 && direction == SPA_DIRECTION_INPUT) {
			unsigned c0 = 0, c1 = 0;
			if (sn && sn->buffer && n_buffers > 0 && n_buffers < 64) {
				/* SPA stream node buffer array is opaque; log descriptor flags only. */
			}
			pw_log_warn("PWU_IN_BIND node=%s port=%u mix=%u n=%u c0=%u c1=%u",
				nm, port_id, mix_id, n_buffers, c0, c1);
		}
		if (n_buffers == 0 && direction == SPA_DIRECTION_INPUT)
			pw_log_warn("PWU_IN_CLEAR node=%s port=%u mix=%u", nm, port_id, mix_id);
	}
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
