from pathlib import Path
# Stronger than pool-address tracking: the server-side remote-node proxy has unique
# access to the consumer's exported buffers and knows exactly when a client endpoint dies.
# On endpoint clear, retire any busy reference that belonged to that endpoint's client
# (not only map offsets); this is the server-retirement mechanism requested by owner.
p=Path('/root/cam-m12-final/solargeddon/src-work/src/modules/module-client-node/remote-node.c')
s=p.read_text()
# pwu_mix_retire_busy already tracks descriptors; ensure clear_mix invokes it even when empty.
needle='''	clear_buffers(data, mix);
	pw_array_clear(&mix->buffers);
````
# not found exact due prior patch
needle='''	clear_buffers(data, mix);
	pw_array_clear(&mix->buffers);
	pw_array_clear(&mix->busy_claims);
'''
rep='''	if (mix->port && mix->port->direction == SPA_DIRECTION_OUTPUT)
		pwu_mix_retire_busy(data, mix);
	clear_buffers(data, mix);
	pw_array_clear(&mix->buffers);
	pw_array_clear(&mix->busy_claims);
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
