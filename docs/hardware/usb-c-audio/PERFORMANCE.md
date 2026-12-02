# Performance evidence

No performance improvement percentages are claimed. USB hotplug processing now
uses kernel uevents/Pulse subscriptions with 150 ms burst coalescing and a 30-second
recovery reconcile, replacing a 3-second discovery loop. This is an implementation
change, not a measured latency or CPU result.

Physical switching latency, five-cycle leak checks, call jitter, clock drift,
xrun counts and suspend/resume performance are NOT_RUN. Playback stalled at the
kernel hardware pointer, so media/call performance acceptance is blocked.
