CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra -Werror
nuxel-incoming-call-watch: incoming-call-watch.c
	$(CC) $(CFLAGS) $(shell pkg-config --cflags gio-2.0 libpulse-simple) -o $@ $< $(shell pkg-config --libs gio-2.0 libpulse-simple) -lm
