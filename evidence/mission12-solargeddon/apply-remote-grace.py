from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
needle='''	if (peer_id == SPA_ID_INVALID) {
		if (mix == NULL)
			return -EINVAL;
		clear_mix(data, mix);
	} else {
'''
rep='''	if (peer_id == SPA_ID_INVALID) {
		if (mix == NULL)
			return -EINVAL;
		/* The server removed this consumer endpoint. Retire its own old
		 * buffer claims immediately here, while the endpoint is no longer
		 * linked and before the re-negotiated mapping replaces it. */
		fprintf(stderr, "PWU_MIX_RETIRE node=%s dir=%d port=%u mix=%u\\n",
			data->node && data->node->name ? data->node->name : "?",
			direction, port_id, mix_id);
		if (direction == SPA_DIRECTION_OUTPUT)
			pwu_mix_retire_busy(data, mix);
		if (pwu_stream_mark_transport_orphaned != NULL) {
			struct pw_stream *st = pwu_impl_node_get_stream != NULL ?
				pwu_impl_node_get_stream(data->node) : NULL;
			if (st != NULL)
				pwu_stream_mark_transport_orphaned(st);
		}
		clear_mix(data, mix);
	} else {
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
