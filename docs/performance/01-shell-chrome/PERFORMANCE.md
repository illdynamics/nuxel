# Performance

Structural change: one periodic JavaScript ownership poll (nominally six status reads per minute while active) removed from navigation.js. This is a source-derived count, not a measured runtime improvement. The browser nav DOM is not instantiated on handset mode.

CPU/PSS, wakeups, render calls, subprocess counts, transition latency, and restart latency: NOT_RUN. Measure baseline and candidate under identical network/display/workload conditions on device. Do not claim percentage improvements without evidence.
