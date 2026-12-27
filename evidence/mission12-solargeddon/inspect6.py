from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/impl-link.c')
s=p.read_text()
needle='''	port_set_io(this, this->input, SPA_IO_Buffers, NULL, 0,
			&this->rt.in_mix);

	impl->activated = false;
'''
rep='''	fprintf(stderr, "LINK_DEACT input_remove=%d\\n", this->destroyed?2:1);
	port_set_io(this, this->input, SPA_IO_Buffers, NULL, 0,
			&this->rt.in_mix);

	impl->activated = false;
'''
assert needle in s
s=s.replace(needle,rep,1)
# log link destroy entry
needle='''	link->destroyed = true;
	pw_impl_link_emit_destroy(link);
'''
rep='''	link->destroyed = true;
	fprintf(stderr, "LINK_DESTROY in=%s:%u out=%s:%u\\n",
		link->input && link->input->node ? link->input->node->name : "?",
		link->input ? link->input->port_id : 999,
		link->output && link->output->node ? link->output->node->name : "?",
		link->output ? link->output->port_id : 999);
	pw_impl_link_emit_destroy(link);
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
