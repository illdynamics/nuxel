from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewiresrc.c')
s=p.read_text()
# in create, after obtaining buf and before break, when dequeue returns null avoid extra wait if process already signalled:
# Replace the wait after failed dequeue to only wait when not a stale null; instead dequeue in loop with a short timed wait
needle='''    } else {
      pw_thread_loop_wait (pwsrc->stream->core->loop);
    }
'''
rep='''    } else {
      pw_thread_loop_wait (pwsrc->stream->core->loop);
    }
'''
# Actual issue: on_process signal can be missed between dequeue NULL and wait; pw_thread_loop_wait should wait on main loop callback.
# Log whether signal pending / count. Add bounded timedwaits and immediate retry once.
rep='''    } else {
      pw_thread_loop_wait (pwsrc->stream->core->loop);
    }
'''
# no-op now; build shows wait_us missing perhaps means code path not executed
p.write_text(s)
