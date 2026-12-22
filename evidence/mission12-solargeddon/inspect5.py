from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/impl-link.c')
s=p.read_text()
needle='''	if (pwu_stream_disconnect_notify != NULL)
		pwu_stream_disconnect_notify(port->node);
'''
rep='''	fprintf(stderr, "LINK_IN_REMOVE node=%s dir=%d port=%u nodeptr=%p\\n",
		port->node && port->node->name ? port->node->name : "?",
		port->direction, port->port_id, (void*)port->node);
	if (pwu_stream_disconnect_notify != NULL)
		pwu_stream_disconnect_notify(port->node);
	else fprintf(stderr, "LINK_IN_REMOVE hook nil\\n");
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
