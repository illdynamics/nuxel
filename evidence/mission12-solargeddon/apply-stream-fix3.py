from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
# Move map helpers after struct stream is known (currently struct pw_impl_node is known via headers anyway)
# Compilation will tell.
# Add module load-time notification: use weak compile-time symbol? module will define it and server is exported.
needle='''#define PWU_EXPORT __attribute__((visibility("default")))
struct pw_stream **pwu_impl_node_get_stream(struct pw_impl_node *node)
{
	/* Defined after struct stream so the reverse lookup stays in libpipewire. */
	return NULL;
}
'''
# this shouldn't exist
assert needle not in s
# register should happen before node gets exported/roundtrip, already after create.
p.write_text(s)
