#!/usr/bin/env python3
from pathlib import Path

ROOT = Path('/root/cam-m12-final/solargeddon/src-work')
priv = ROOT / 'src/pipewire/private.h'
link = ROOT / 'src/pipewire/impl-link.c'

s = priv.read_text()
old = '''\tuint32_t peer_id;\n\tbool have_buffers;\n'''
if old not in s:
    raise SystemExit('private.h mix anchor missing')
s = s.replace(old, old + '\tstruct spa_buffer *busy_buffers[64];\n\tuint32_t n_busy_buffers;\n', 1)
priv.write_text(s)

s = link.read_text()
needle = 'static void input_remove(struct pw_impl_link *this, struct pw_impl_port *port)\n{'
if needle not in s:
    raise SystemExit('input_remove anchor missing')
helper = r'''/* Retire references held by an input link when that link is removed.
 *
 * The busy counter is shared-memory metadata exported by the producer. It is
 * normally balanced by the input client. A hard-killed client cannot perform
 * its final decrements. At link teardown the server still owns the exact
 * output/input link objects and buffer descriptors, so it can retire the
 * connection's remaining references without touching another live link.
 * Only a stable positive count is retired, and only while the link is being
 * destroyed. A simultaneous transfer keeps the count unstable and is left for
 * the normal producer dequeue/EBUSY path.
 */
static void retire_link_busy(struct pw_impl_link *this)
{
    struct pw_impl_port_mix *mix = &this->rt.in_mix;
    struct spa_io_buffers *io = mix->io[0];
    struct spa_meta_busy *busy[64];
    uint32_t n_busy = 0, i;

    if (io == NULL || io->status == SPA_STATUS_HAVE_DATA)
        return;
    if (mix->n_busy_buffers > 64)
        return;

    for (i = 0; i < mix->n_busy_buffers; i++) {
        struct spa_buffer *buf = mix->busy_buffers[i];
        struct spa_meta_busy *m;
        uint32_t before, after;

        if (buf == NULL)
            continue;
        m = spa_buffer_find_meta_data(buf, SPA_META_Busy, sizeof(*m));
        if (m == NULL)
            continue;
        before = SPA_ATOMIC_LOAD(m->count);
        after = SPA_ATOMIC_LOAD(m->count);
        if (before == after && before > 0 && before <= 8)
            busy[n_busy++] = m;
    }

    for (i = 0; i < n_busy; i++) {
        uint32_t before = SPA_ATOMIC_LOAD(busy[i]->count);
        uint32_t after = SPA_ATOMIC_LOAD(busy[i]->count);
        if (before == after && before > 0 && before <= 8)
            SPA_ATOMIC_STORE(busy[i]->count, 0);
    }
}

'''
s = s.replace(needle, helper + needle, 1)
s = s.replace('\tinput_set_busy_id(this, SPA_ID_INVALID, SPA_ID_INVALID);\n\n\tspa_hook_remove',
              '\tretire_link_busy(this);\n\tinput_set_busy_id(this, SPA_ID_INVALID, SPA_ID_INVALID);\n\n\tspa_hook_remove', 1)
link.write_text(s)

# Keep the descriptor snapshot in module-client-node's own mix, next to the
# exact metadata descriptors it parses, and mirror it into the internal server
# port mix when use_buffers reaches the server port.
cn = ROOT / 'src/modules/module-client-node/client-node.c'
s = cn.read_text()
old = '''struct mix {\n\tuint32_t mix_id;\n\tstruct port *port;\n\tuint32_t peer_id;\n\tuint32_t n_buffers;\n\tuint32_t impl_mix_id;\n\tstruct buffer buffers[MAX_BUFFERS];\n};'''
new = '''struct mix {\n\tuint32_t mix_id;\n\tstruct port *port;\n\tuint32_t peer_id;\n\tuint32_t n_buffers;\n\tuint32_t impl_mix_id;\n\tstruct buffer buffers[MAX_BUFFERS];\n\tstruct spa_buffer *busy_buffers[64];\n\tuint32_t n_busy_buffers;\n};'''
if old not in s:
    raise SystemExit('client-node struct mix anchor missing')
s = s.replace(old, new, 1)
anchor = '''\tmix->n_buffers = n_buffers;\n\n\treturn pw_client_node_resource_port_use_buffers(impl->resource,'''
if anchor not in s:
    raise SystemExit('client-node mix end anchor missing')
replacement = '''\tmix->n_buffers = n_buffers;\n\tmix->n_busy_buffers = 0;\n\tfor (i = 0; i < n_buffers && i < 64; i++)\n\t\tmix->busy_buffers[i] = &mix->buffers[i].buffer;\n\tmix->n_busy_buffers = SPA_MIN(n_buffers, 64);\n\n\treturn pw_client_node_resource_port_use_buffers(impl->resource,'''
s = s.replace(anchor, replacement, 1)
cn.write_text(s)

# The transport maps the server-side descriptor world into the remote client;
# the portable ownership retire lives on the client-node proxy's node port,
# where the exact producer descriptor is visible on input links. To provide
# that exact mapping, have pw_impl_port_use_buffers retain a sparse descriptor
# snapshot on the actual mix before asking the mixer.
port = ROOT / 'src/pipewire/impl-port.c'
s = port.read_text()
old = '''\tif (n_buffers == 0 && port->state <= PW_IMPL_PORT_STATE_READY)\n\t\treturn 0;\n'''
if old not in s:
    raise SystemExit('impl-port use_buffers anchor missing')
new = '''\tmix->n_busy_buffers = SPA_MIN(n_buffers, 64);\n\tfor (uint32_t bi = 0; bi < mix->n_busy_buffers; bi++)\n\t\tmix->busy_buffers[bi] = buffers[bi];\n\n''' + old
s = s.replace(old, new, 1)
port.write_text(s)
