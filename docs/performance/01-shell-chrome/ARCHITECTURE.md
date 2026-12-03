# Current partial architecture

The handset host message-handler capability fixes native navigation ownership for the page lifetime; it is not inferred from user agent, native OSK, lock state, FIFO or renderer visibility. The browser navigation template is only instantiated in browser/VM mode. Cached old HTML is defensively cleaned by new navigation.js.

The supervisor holds a stable flock inode; its PID file is diagnostics only. Native renderers independently hold a CLOEXEC lock before logs/FIFOs/Wayland mapping. Worker shell processes do not inherit supervisor lock descriptor 9. Graceful TERM is forwarded to each worker's direct child.

The topbar architecture is intentionally still hybrid: Home DOM model and presentation, native statusbar for native foreground applications. A single native topbar with verified parity is the target, not a claimed result. Canonical lock-state and all authentication logic are unchanged. Shared geometry, authoritative foreground policy, actual PID diagnostics and SIGKILL/orphan recovery remain open.
