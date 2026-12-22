from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
# Add a private per-node stream lookup table and lifecycle accessors.
needle='''struct queue {
'''
rep='''/* Same-version reverse lookup from the loopback node created by a stream.
 * Entries are added and removed only under the thread's main loop. */
#define PWU_STREAMS 32
static struct { struct pw_impl_node *node; struct pw_stream *stream; } pwu_stream_map[PWU_STREAMS];

static void pwu_register_stream(struct pw_stream *stream)
{
	uint32_t i;
	if (stream == NULL || stream->node == NULL)
		return;
	for (i = 0; i < PWU_STREAMS; i++)
		if (pwu_stream_map[i].stream == NULL) {
			pwu_stream_map[i].node = stream->node;
			pwu_stream_map[i].stream = stream;
			return;
		}
}

static void pwu_forget_stream(struct pw_stream *stream)
{
	uint32_t i;
	for (i = 0; i < PWU_STREAMS; i++)
		if (pwu_stream_map[i].stream == stream)
			pwu_stream_map[i].node = NULL, pwu_stream_map[i].stream = NULL;
}

#define PWU_EXPORT __attribute__((visibility("default")))
PWU_EXPORT struct pw_stream *pwu_impl_node_get_stream(struct pw_impl_node *node)
{
	uint32_t i;
	for (i = 0; i < PWU_STREAMS; i++)
		if (node != NULL && pwu_stream_map[i].node == node)
			return pwu_stream_map[i].stream;
	return NULL;
}

struct queue {
'''
assert needle in s
s=s.replace(needle,rep,1)
# register after implementation is installed and node exists
needle='''	pw_impl_node_set_active(stream->node,
			!SPA_FLAG_IS_SET(impl->flags, PW_STREAM_FLAG_INACTIVE));
'''
rep='''	pwu_register_stream(stream);
	pw_impl_node_set_active(stream->node,
			!SPA_FLAG_IS_SET(impl->flags, PW_STREAM_FLAG_INACTIVE));
'''
assert needle in s
s=s.replace(needle,rep,1)
# forget before destroying node on disconnect
needle='''	if (stream->proxy) {
		pw_proxy_destroy(stream->proxy);
		stream->proxy = NULL;
	}

	if (stream->node)
		pw_impl_node_destroy(stream->node);
'''
rep='''	if (stream->proxy) {
		pw_proxy_destroy(stream->proxy);
		stream->proxy = NULL;
	}

	pwu_forget_stream(stream);
	if (stream->node)
		pw_impl_node_destroy(stream->node);
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
