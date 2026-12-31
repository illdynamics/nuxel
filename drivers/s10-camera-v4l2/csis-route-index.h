// SPDX-License-Identifier: GPL-2.0-only
#ifndef S10_CSIS_ROUTE_INDEX_H
#define S10_CSIS_ROUTE_INDEX_H

/* Removing a peer fills its slot with the old last peer. Preserve the active
 * peer's identity across that compaction, including when it was the last peer. */
static inline unsigned int csis_active_after_unbind(unsigned int active,
		unsigned int removed, unsigned int old_count)
{
	unsigned int remaining = old_count - 1;

	if (!remaining)
		return 0;
	if (active == removed)
		return removed < remaining ? removed : remaining - 1;
	if (active == old_count - 1)
		return removed;
	return active < remaining ? active : remaining - 1;
}

#endif
