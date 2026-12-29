// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include "csis-route-index.h"

int main(void)
{
	struct {
		unsigned int active, removed, count, expected;
	} cases[] = {
		{2, 0, 3, 0}, /* active last peer moves into removed slot */
		{1, 0, 3, 1}, /* active peer stays in place */
		{1, 1, 3, 1}, /* selected peer removed, last survivor takes slot */
		{2, 2, 3, 1}, /* selected last peer removed */
		{1, 0, 2, 0},
		{0, 0, 1, 0},
		{8, 0, 3, 1}, /* fail closed to a surviving slot */
	};
	unsigned int i;

	for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++)
		assert(csis_active_after_unbind(cases[i].active, cases[i].removed,
				cases[i].count) == cases[i].expected);
	return 0;
}
