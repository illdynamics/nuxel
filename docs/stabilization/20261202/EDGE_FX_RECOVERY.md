# Edge FX investigation

8a863049 contains the morning unlock pulse implementation. Current and deployed edge-lighting.js match, and there is no diff from that morning revision for this file. It subscribes to nuxel:lockscreen-hidden and calls playLifecycle('unlock'). This proves presence of a handler, not authoritative trigger correctness or visible animation.

Pending: trace successful security-provider transition through event emission, surface ordering, animation state and display power; confirm failed authentication never triggers it. No alternate animation implementation created. Physical confirmation and reboot test: NOT_RUN.
