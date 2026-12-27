# Build the pinned 4.14 AF_NFC helper for the native Nuxel target.
# No Android NDK or Android libraries are linked.  The resulting executable
# has only libc/libpthread (or is statically linked when CROSS_COMPILE_STATIC=1).
PREFIX ?= /usr
CROSS_COMPILE ?=
ifeq ($(origin CC),default)
CC := $(CROSS_COMPILE)gcc
endif
CC ?= $(CROSS_COMPILE)gcc
CFLAGS ?= -O2 -Wall -Wextra -Werror -std=c11
LDFLAGS += -static
BIN ?= nuxel-nfc-aid

all: $(BIN)

$(BIN): nuxel-nfc-aid.c
	$(CC) $(CPPFLAGS) $(CFLAGS) -o $@ $< $(LDFLAGS)

install: $(BIN)
	install -d -m 0755 $(DESTDIR)$(PREFIX)/libexec/nuxel
	install -m 0755 $(BIN) $(DESTDIR)$(PREFIX)/libexec/nuxel/nuxel-nfc-aid

clean:
	rm -f $(BIN)

verify: $(BIN)
	file $(BIN)
	@case "$$(file $(BIN))" in *ELF\ 64-bit*aarch64*static*) ;; *) echo "not a static aarch64 ELF" >&2; exit 1;; esac
