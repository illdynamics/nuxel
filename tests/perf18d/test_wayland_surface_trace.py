import importlib.machinery
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
loader = importlib.machinery.SourceFileLoader('trace', str(ROOT/'tools/s10plus/a67/wayland-surface-trace.py'))
spec = importlib.util.spec_from_loader(loader.name, loader)
trace = importlib.util.module_from_spec(spec)
loader.exec_module(trace)


def parse(*messages):
    return trace.classify('[ 123.000] ' + m for m in messages)


def test_create_attach_commit_reuse_and_shm():
    result = parse('-> wl_compositor@3.create_surface(new id wl_surface@8)',
                   '-> zwp_linux_buffer_params_v1@9.create_immed(new id wl_buffer@10, 64, 64, 1, 0)',
                   '-> wl_surface@8.attach(wl_buffer@10, 0, 0)',
                   '-> wl_surface@8.commit()',
                   '-> wl_surface@8.commit()',
                   '-> wl_buffer@10.destroy()',
                   '-> wl_shm_pool@11.create_buffer(new id wl_buffer@10, 0, 64, 64, 256, 0)',
                   '-> wl_surface@8.attach(wl_buffer@10, 0, 0)',
                   '-> wl_surface@8.commit()')
    assert result['surfaces']['8:1'] == {'dmabuf': 1, 'no_new_buffer': 1, 'shm': 1}


def test_async_buffer_and_surface_generation():
    result = parse('-> wl_compositor@3.create_surface(new id wl_surface@8)',
                   '-> zwp_linux_buffer_params_v1@9.create(64, 64, 1, 0)',
                   'zwp_linux_buffer_params_v1@9.created(new id wl_buffer@10)',
                   '-> wl_surface@8.attach(wl_buffer@10, 0, 0)',
                   '-> wl_buffer@10.destroy()',
                   '-> wl_surface@8.commit()',
                   '-> wl_surface@8.destroy()',
                   '-> wl_compositor@3.create_surface(new id wl_surface@8)',
                   '-> wl_surface@8.attach(wl_buffer@10, 0, 0)',
                   '-> wl_surface@8.commit()')
    assert result['surfaces']['8:1'] == {'dmabuf': 1}
    assert result['surfaces']['8:2'] == {'unknown': 1}


def test_incomplete_or_failed_trace():
    result = parse('-> wl_surface@8.attach(wl_buffer@10, 0, 0)',
                   'zwp_linux_buffer_params_v1@9.failed()',
                   'wl_display@1.error(wl_surface@8, 0, "bad buffer")')
    assert len(result['errors']) == 3
