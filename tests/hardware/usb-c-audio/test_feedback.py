import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]

def load():
    spec = importlib.util.spec_from_file_location('feedback', ROOT/'tools/hardware/usb-c-audio/notes-feedback.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def run_wait(tmp_path, initial, fresh=None):
    mod = load(); mod.ROOT = tmp_path
    note = tmp_path/'usbc-test-a1.json'; note.write_text(json.dumps({'body':initial}))
    os.utime(note, ns=(100,100))
    elapsed = [0.0]
    def sleep(delta):
        elapsed[0] += delta
        if fresh is not None and elapsed[0] >= 1:
            note.write_text(json.dumps({'body':fresh})); os.utime(note, ns=(300,300))
    out = io.StringIO()
    with patch('sys.argv', ['notes-feedback.py','wait','a1']), \
         patch.object(mod.time, 'time_ns', return_value=200), \
         patch.object(mod.time, 'monotonic', side_effect=lambda:elapsed[0]), \
         patch.object(mod.time, 'sleep', side_effect=sleep), contextlib.redirect_stdout(out):
        mod.main()
    return json.loads(out.getvalue()), elapsed[0]

def test_previous_yes_cannot_satisfy_new_window(tmp_path):
    result, duration = run_wait(tmp_path,'yes')
    assert result['owner_response'] is None and result['outcome'] == 'STALE_NOTE'

def test_empty_wait_gets_full_window(tmp_path):
    result, duration = run_wait(tmp_path,'')
    assert result['result'] == 'FAIL' and result['outcome'] == 'TIMEOUT' and duration >= 30

def test_fresh_yes_and_no_are_isolated(tmp_path):
    for value, expected in [(' YES\n','PASS'), ('no','FAIL')]:
        result, duration = run_wait(tmp_path,'',value)
        assert result['result'] == expected and duration >= 1

def test_arbitrary_text_never_confirms(tmp_path):
    result, duration = run_wait(tmp_path,'','yesterday yes indeed')
    assert result['owner_response'] is None and duration >= 30

def test_prepare_never_overwrites_existing_note(tmp_path):
    mod = load(); mod.ROOT = tmp_path
    note = tmp_path/'usbc-test-a1.json'; note.write_text('existing')
    with patch('sys.argv',['notes-feedback.py','prepare','a1']):
        try: mod.main()
        except FileExistsError: pass
        else: raise AssertionError('must refuse existing file')
    assert note.read_text() == 'existing'
