from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
needle='''	spa_list_remove(&mix->link);

	clear_buffers(data, mix);
	pw_array_clear(&mix->buffers);
'''
rep='''	spa_list_remove(&mix->link);

	if (mix->port && mix->port->direction == SPA_DIRECTION_OUTPUT)
		pwu_mix_retire_busy(data, mix);
	clear_buffers(data, mix);
	pw_array_clear(&mix->buffers);
	pw_array_clear(&mix->busy_claims);
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
