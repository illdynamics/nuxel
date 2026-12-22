from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/src-work/src/pipewire/stream.c')
s=p.read_text()
# reset io unconditionally in clear_buffers for input already
# The waiter was already signaled by old process; re-signal loop after new IO set to wake gst
needle='''static int impl_port_set_io(void *object, enum spa_direction direction, uint32_t port_id,
			    uint32_t id, void *data, size_t size)
'''
rep='''static int impl_port_set_io(void *object, enum spa_direction direction, uint32_t port_id,
			    uint32_t id, void *data, size_t size)
'''
# Not needed.
p.write_text(s)
