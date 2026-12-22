from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
# reset io at peer loss already ; reset on format parameter as well, and reset queues/order
needle='''	case SPA_PARAM_Format:
		clear_buffers(stream);
		user = impl->params[NODE_Format].user;
		break;
'''
rep='''	case SPA_PARAM_Format:
		clear_buffers(stream);
		// A new negotiation starts with fresh IO state; old server-side
		// HAVE_DATA must not suppress the consumer process callback.
		if (impl->direction == SPA_DIRECTION_INPUT && impl->io != NULL) {
			impl->io->status = SPA_STATUS_NEED_DATA;
			impl->io->buffer_id = SPA_ID_INVALID;
		}
		user = impl->params[NODE_Format].user;
		break;
'''
assert needle in s
s=s.replace(needle,rep,1)
p.write_text(s)
