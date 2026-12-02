# Authentication investigation

Persisted primary method is pattern; configuration was read only through selected non-secret fields. PIN fallback availability has not been independently verified. Existing credential hashes and secrets remain private and unchanged.

Deployed lockscreen-auth.js matches repository source. In show(), an unanswered status becomes last || 'pin'. git blame identifies 8a8e5bbb (November 15), so the recent firewall commit cannot be called its introducing commit. status() also asks the fingerprint provider synchronously; timing remains to be measured.

Required correction remains pending: resolve the authoritative method early, use neutral loading if no valid answer, remain locked, and retain configured fallback. Do not hardcode pattern. Cold/warm boot, provider delay/restart, fallback return and ten physical lock cycles: NOT_RUN.
