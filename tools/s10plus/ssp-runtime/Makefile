# Host cross-build only; no deployment or hardware access.
CROSS ?= aarch64-linux-gnu-
CC = $(CROSS)gcc
READELF = $(CROSS)readelf
OUT ?= build
WARN = -Wall -Wextra -Werror

.PHONY: all check
all: $(OUT)/isolation-probe $(OUT)/libssp-log-stderr.so

$(OUT):
	mkdir -p $@

$(OUT)/isolation-probe: isolation_probe.c | $(OUT)
	$(CC) -static -O2 $(WARN) -o $@ $<
	! $(READELF) -l $@ | grep -q INTERP

$(OUT)/libssp-log-stderr.so: android_log_stderr.c | $(OUT)
	$(CC) -shared -fPIC -nostdlib -fno-stack-protector -O2 $(WARN) \
		-Wl,-soname,libssp-log-stderr.so -o $@ $<
	! $(READELF) -d $@ | grep -q NEEDED

check:
	python3 -S -m unittest -v test_isolation.py
	python3 -m unittest -v test_extract_gnss_symbols.py
	python3 -m unittest -v test_meif_codec.py
	python3 -m unittest -v test_meif_command_frame.py
	python3 -m unittest -v test_meif_message_catalog.py
	python3 -m unittest -v test_gnss_navigation.py
	python3 -m unittest -v test_gnss_observation_adapter.py
	python3 -m unittest -v test_reference_harness.py
	python3 -m unittest -v test_meif_transaction.py
	python3 -m unittest -v test_esw_rpc_stream.py
	python3 -m unittest -v test_meif_measurement_layout.py
	python3 -m unittest -v test_asic_config_harness.py
	python3 -m unittest -v test_asic_config_tables.py
	python3 -m unittest -v test_acquisition_driver_harness.py
	python3 -m unittest -v test_meif_8002_envelope.py
