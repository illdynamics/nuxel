/* SPDX-License-Identifier: GPL-2.0-only
 * Offline test for the tzts_daemon-equivalent loader's driver-TA filename
 * -> wire-UUID mapping. Mirrors parse_uuid_filename() in tzts-loader.c.
 * No device access.
 */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>

typedef struct { uint32_t tl; uint16_t tm; uint16_t thv; uint8_t csn[8]; } u;

static int parse(const char *name, u *out)
{
	if (strlen(name) != 36) return 0;
	if (name[8]!='-' || name[13]!='-' || name[18]!='-' || name[23]!='-') return 0;
	static const char prefix[] = "00000000-0000-0000-0000-";
	if (strncmp(name, prefix, strlen(prefix)) != 0) return 0;
	const char *tail = name + strlen(prefix);
	if (strlen(tail) != 12) return 0;
	unsigned char b[6];
	for (int i = 0; i < 6; i++) {
		char hi = tail[i*2], lo = tail[i*2+1];
		int hv = hi <= '9' ? hi - '0' : (hi >= 'a' ? hi - 'a' + 10 : hi - 'A' + 10);
		int lv = lo <= '9' ? lo - '0' : (lo >= 'a' ? lo - 'a' + 10 : lo - 'A' + 10);
		if (hv < 0 || hv > 15 || lv < 0 || lv > 15) return 0;
		b[i] = (unsigned char)((hv << 4) | lv);
	}
	memset(out, 0, sizeof(*out));
	memcpy(out->csn + 2, b, 6);
	return 1;
}

int main(void)
{
	u o;
	/* EFUL1 SST driver TA: ...00535453540b -> "S", "S", "T", 0x0b */
	assert(parse("00000000-0000-0000-0000-00535453540b", &o));
	assert(o.csn[2]==0x00 && o.csn[3]==0x53 && o.csn[4]==0x54 && o.csn[5]==0x53 && o.csn[6]==0x54 && o.csn[7]==0x0b);
	/* VLTKDV: ...564c544b4456 -> "V","L","T","K","D","V" */
	assert(parse("00000000-0000-0000-0000-564c544b4456", &o));
	assert(o.csn[2]==0x56 && o.csn[3]==0x4c && o.csn[4]==0x54 && o.csn[5]==0x4b && o.csn[6]==0x44 && o.csn[7]==0x56);
	/* fingerprint TA uses the FINGE\02 low bytes; not a driver, but parses */
	assert(parse("00000000-0000-0000-0000-46494e474502", &o));
	assert(o.csn[2]==0x46 && o.csn[7]==0x02);
	/* reject non-UUID / wrong length / bad hex */
	assert(!parse("not-a-uuid", &o));
	assert(!parse("00000000-0000-0000-0000-005354535", &o));
	assert(!parse("00000000-0000-0000-0000-005354535x0b", &o));
	assert(!parse("8c509781-1234-5678-9abc-def012345678", &o));
	assert(!parse("", &o));
	return 0;
}
