#!/usr/bin/env python3
"""Machine-code-verified model of the vendor GlMeSrdTransaction serialization.

This is an *offline reference*.  It records the exact transaction-building
semantics recovered from the hash-matched DTK9 `gpsd`
(SHA-256 502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd).

Every fact below was read from the AArch64 machine code, not from symbol names
alone.  It never opens a device and never sends anything.

Recovered function boundaries (virtual addresses in the matched gpsd):
  GlMeSrdTransaction::Add             0x49541c
  GlMeSrdTransaction::AddMethodHeader 0x4954b0
  GlMeSrdTransaction::AddMethodData   0x495520
  GlMeSrdTransaction::Complete        0x495674
  GlMeSrdTransaction::IsBigEndian     0x495708
  GlMeSrdTransaction::~Transaction    0x495718
  GlMeSrdReliableTransaction ctor     0x4953e8
  GlMeSrdNormalTransaction   ctor     0x49538c
  GlMeSrdTransactionManager::SetDacData 0x494c3c

--------------------------------------------------------------------------------
Method-record ("DAC data") wire layout
--------------------------------------------------------------------------------
`GlMeSrdTransactionManager::SetDacData(this, buf, len)` (0x494c3c) consumes a
buffer whose first byte is a flags/type selector (bit 0 selects the reliable
transaction), followed by zero or more self-delimiting method records:

    record := payload_len(u8) method_id(u8) sub_id(u8) payload(payload_len)

The loop (0x494cd0..0x494d0c) loads, in this exact order:
    w4 = buf[off]            -> payload_len  (ldrb w4,[x20,x9]; x9=off)
    w1 = buf[off+1]          -> method_id    (ldrb w1,[x20,x8]; x8=off+1)
    w2 = buf[off+2]          -> sub_id       (ldrb w2,[x20,x8]; x8=off+2)
    x3 = buf + off + 3       -> payload pointer
    next_off = off + 3 + payload_len
and calls GlMeSrdTransaction::Add(this, method_id, sub_id, payload, payload_len)
for every record while next_off <= total_len.

So each record is laid out as:
    record := payload_len(u8) method_id(u8) sub_id(u8) payload(payload_len)
"""

# Virtual addresses of the recovered boundaries (gpsd, aarch64).
ADDR_ADD = 0x49541C
ADDR_ADD_METHOD_HEADER = 0x4954B0
ADDR_ADD_METHOD_DATA = 0x495520
ADDR_COMPLETE = 0x495674
ADDR_IS_BIG_ENDIAN = 0x495708
ADDR_CTOR_RELIABLE = 0x4953E8
ADDR_CTOR_NORMAL = 0x49538C
ADDR_SET_DAC_DATA = 0x494C3C

# It is NOT an independent byte stream: the transaction encodes each method as a
# 3-byte header followed by the payload, and the header packs the length high
# bits with the method id.  This is the *decoded* header, before the bit-level
# Append path (vtable +24/+32/+56/+352 on the builder ifc).


def _uint(value, maximum, name):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("%s outside 0..%d" % (name, maximum))
    return value


def _method_header(method_id, sub_id, payload_len):
    """Reconstruct the 3-byte method header written by Add (0x49541c).

    From the disassembly of Add:
        [sp+4] = strb w4                  -> payload_len & 0xff
        [sp+5] = strb w8                  -> low byte of (((len>>2)&0xc0)
                                                     + method_id + ((len>>5)&0x20))
        [sp+6] = strb w2                  -> sub_id & 0xff
    """
    # Constrained pre-pack model only; no firmware acceptance claim.
    _uint(method_id, 0x1F, "method id")
    _uint(sub_id, 0xFF, "sub id")
    _uint(payload_len, 0x7FF, "payload length")
    b0 = payload_len & 0xFF
    b1 = (((payload_len >> 2) & 0xC0) + (method_id & 0xFF)
          + ((payload_len >> 5) & 0x20)) & 0xFF
    b2 = sub_id & 0xFF
    return bytes((b0, b1, b2))


def decode_method_header(hdr):
    """Historical diagnostic API: method low five bits, sub ID, length low byte.

    See decode_method_header_full for the constrained pre-pack model.
    Neither function decodes the final transaction bitstream.
    """
    if len(hdr) != 3:
        raise ValueError("method header is 3 bytes")
    length_low = hdr[0]
    method_id_low = hdr[1] & 0x1F          # only the low 5 bits are unambiguous
    sub_id = hdr[2]
    return method_id_low, sub_id, length_low


def decode_method_header_full(hdr):
    """Inverse of the constrained temporary header, NOT final wire framing."""
    method_id, sub_id, length_low = decode_method_header(hdr)
    length = length_low | ((hdr[1] & 0xC0) << 2) | ((hdr[1] & 0x20) << 5)
    return method_id, sub_id, length


class MethodRecord:
    """One decoded acquisition method from a DAC-data buffer."""

    __slots__ = ("method_id", "sub_id", "payload")

    def __init__(self, method_id, sub_id, payload):
        self.method_id = _uint(method_id, 0xFF, "method id")
        self.sub_id = _uint(sub_id, 0xFF, "sub id")
        if not isinstance(payload, (bytes, bytearray, memoryview)):
            raise ValueError("payload must be bytes-like")
        self.payload = bytes(payload)

    def header(self):
        return _method_header(self.method_id, self.sub_id, len(self.payload))

    def __repr__(self):
        return ("MethodRecord(method_id=%#x, sub_id=%#x, payload=%r)"
                % (self.method_id, self.sub_id, self.payload.hex()))

    def __eq__(self, other):
        return (isinstance(other, MethodRecord)
                and self.method_id == other.method_id
                and self.sub_id == other.sub_id
                and self.payload == other.payload)


def parse_dac_data(buf):
    """Parse a SetDacData buffer into method records (exact machine-code model).

    Returns (flags_byte, [MethodRecord...]).  A trailing byte count that does
    not align to a complete record raises ValueError.  This mirrors the vendor
    loop bounds: records are consumed while next_off <= total_len.
    """
    if not isinstance(buf, (bytes, bytearray, memoryview)) or not buf:
        raise ValueError("DAC data must be nonempty bytes-like input")
    buf = bytes(buf)
    flags = buf[0]
    total = len(buf)
    records = []
    off = 1
    while off < total:
        if off + 2 >= total:
            raise ValueError("truncated method record header at offset %d" % off)
        payload_len = buf[off]
        method_id = buf[off + 1]
        sub_id = buf[off + 2]
        end = off + 3 + payload_len
        if end > total:
            raise ValueError(
                "method record at offset %d extends past end (%d > %d)"
                % (off, end, total))
        records.append(MethodRecord(method_id, sub_id, buf[off + 3:end]))
        off = end
    if off != total:
        raise ValueError("trailing bytes after last method record at %d" % off)
    return flags, records


def encode_dac_data(flags, records):
    """Inverse of parse_dac_data (strict, no padding invented)."""
    out = bytearray((_uint(flags, 0xFF, "flags"),))
    for r in records:
        if not isinstance(r, MethodRecord):
            raise ValueError("expected MethodRecord")
        if not isinstance(r.payload, (bytes, bytearray, memoryview)):
            raise ValueError("payload must be bytes-like")
        payload = bytes(r.payload)
        out.append(_uint(len(payload), 0xFF, "DAC payload length"))
        out.append(_uint(r.method_id, 0xFF, "method id"))
        out.append(_uint(r.sub_id, 0xFF, "sub id"))
        out.extend(payload)
    return bytes(out)


# -----------------------------------------------------------------------------
# ESW RPC method catalog (recovered from immediate method_id/sub_id operands)
# -----------------------------------------------------------------------------
# Each EswRpc encoder calls GlMeSrdTransaction::Add(this, method_id, sub_id,
# payload, len).  method_id selects the ESW "family", sub_id the method within
# it.  Every pair below was read from the immediate operands immediately before
# the Add/AddMethodHeader call in the matched gpsd (extract_rpc_methods.py).
#
# family 0x0 GCM (general control)
#   0x0 get_version            0x1 rf_set_frequency_plan
#   0x2 apb_masked_set_regs    0x3 rf_set_nco_inc
#   0x4 gpio_configure         0x5 gpio_set
#   0x6 gpio_get               0x7 set_burst_mode
#   0x8 set_gllrpc_priorities  0x9 set_nvram
#   0xa get_nvram              0xb set_blanking
#   0xc enable_ext_lna_control 0xd standby
#   0xe mem_dump_request       0x11 set_glo_code_fft_table
#   0x12 rf_set_frequency_plan_multi_carr (Pike 0x4a0d74)
# family 0x1 STM (stream/test)
#   0x0 echo                    0x1 iq_dump_request
# family 0x2 HRM (hardware recovery/register)
#   0x1 set       0x4 get_next  0x5 set_next  0x6 set_masked  0x7 set_next_masked
# family 0x3 TIM (timing)
#   0x0 time_capture_arm     0x1 time_capture_disarm
#   0x2 freq_capture_arm     0x3 freq_capture_disarm
#   0x4 pps_setup            0x5 pps_program
#   0x7 adjust_measurement_interval 0x8 set_duty_cycling
#   0x9 set_ext_suspend_mode
# family 0x4 JD (jamming detection)
#   0x1 bs_set_all   0x2 tm_set_all   0x3 tm_set_suspend_limits
#   0x4 sm_set_all   0x5 tp_set_all   0x6 gs_set_all
#   0x7 aid_set_all  0x8 mc_gp_set_all 0x9 move_sats_to_bs
#   0xa sm_set_limits 0xb move_sats_from_sniff_to_bs 0xc tm_set_single_svid
# family 0x5 RM (receiver/resource manager)
#   0x0 query_resources  0x1 set_limits  0x2 query_loading
#   0x3 get_usage        0x4 set_search_pivot
# family 0x6 SAT (satellite)
#   0x0 init  0x1 set_aid_id  0x2 set_aiding_control
#   0x3 set_control_flag  0x4 set_track_priority  0x5 kill
# family 0x7 GEOMGR (geofence)
#   0x1 set_areas  0x2 unset_areas  0x3 set_geo_sv_info
#   0x4 unset_geo_sv_info  0x5 set_satposmodel  0x6 unset_satposmodel
#   0x7 set_mode  0x8 dump_fixes  0x9 request_state
#   0xa send_areas_state  0xb send_set_of_msmsts

ESW_RPC_METHODS = {
    # (method_id, sub_id): semantic (symbol-derived, family-verified)
    (0x0, 0x0): "gcm_get_version",
    (0x0, 0x1): "gcm_rf_set_frequency_plan",
    (0x0, 0x2): "gcm_apb_masked_set_registers",
    (0x0, 0x3): "gcm_rf_set_nco_inc",
    (0x0, 0x4): "gcm_gpio_configure",
    (0x0, 0x5): "gcm_gpio_set",
    (0x0, 0x6): "gcm_gpio_get",
    (0x0, 0x7): "gcm_set_burst_mode",
    (0x0, 0x8): "gcm_set_gllrpc_priorities",
    (0x0, 0x9): "gcm_set_nvram",
    (0x0, 0xA): "gcm_get_nvram",
    (0x0, 0xB): "gcm_set_blanking",
    (0x0, 0xC): "gcm_enable_external_lna_control",
    (0x0, 0xD): "gcm_standby",
    (0x0, 0xE): "gcm_mem_dump_request",
    (0x0, 0x11): "gcm_set_glo_code_fft_table",
    (0x0, 0x12): "gcm_rf_set_frequency_plan_multi_carr",
    (0x1, 0x0): "stm_echo",
    (0x1, 0x1): "stm_iq_dump_request",
    (0x2, 0x1): "hrm_set",
    (0x2, 0x4): "hrm_get_next",
    (0x2, 0x5): "hrm_set_next",
    (0x2, 0x6): "hrm_set_masked",
    (0x2, 0x7): "hrm_set_next_masked",
    (0x3, 0x0): "tim_time_capture_arm",
    (0x3, 0x1): "tim_time_capture_disarm",
    (0x3, 0x2): "tim_frequency_capture_arm",
    (0x3, 0x3): "tim_frequency_capture_disarm",
    (0x3, 0x4): "tim_pps_setup",
    (0x3, 0x5): "tim_pps_program",
    (0x3, 0x7): "tim_adjust_measurement_interval",
    (0x3, 0x8): "tim_set_duty_cycling",
    (0x3, 0x9): "tim_set_ext_suspend_mode",
    (0x4, 0x1): "jd_bs_set_all",
    (0x4, 0x2): "jd_tm_set_all",
    (0x4, 0x3): "jd_tm_set_suspend_limits",
    (0x4, 0x4): "jd_sm_set_all",
    (0x4, 0x5): "jd_tp_set_all",
    (0x4, 0x6): "jd_gs_set_all",
    (0x4, 0x7): "jd_aid_set_all",
    (0x4, 0x8): "jd_mc_gp_set_all",
    (0x4, 0x9): "jd_move_sats_to_bs",
    (0x4, 0xA): "jd_sm_set_limits",
    (0x4, 0xB): "jd_move_sats_from_sniff_to_bs",
    (0x4, 0xC): "jd_tm_set_single_svid",
    (0x5, 0x0): "rm_query_resources",
    (0x5, 0x1): "rm_set_limits",
    (0x5, 0x2): "rm_query_loading",
    (0x5, 0x3): "rm_get_usage",
    (0x5, 0x4): "rm_set_search_pivot",
    (0x6, 0x0): "sat_init",
    (0x6, 0x1): "sat_set_aid_id",
    (0x6, 0x2): "sat_set_aiding_control",
    (0x6, 0x3): "sat_set_control_flag",
    (0x6, 0x4): "sat_set_track_priority",
    (0x6, 0x5): "sat_kill",
    (0x7, 0x1): "geofence_set_areas",
    (0x7, 0x2): "geofence_unset_areas",
    (0x7, 0x3): "geofence_set_geo_sv_info",
    (0x7, 0x4): "geofence_unset_geo_sv_info",
    (0x7, 0x5): "geofence_set_satposmodel",
    (0x7, 0x6): "geofence_unset_satposmodel",
    (0x7, 0x7): "geofence_set_mode",
    (0x7, 0x8): "geofence_dump_fixes",
    (0x7, 0x9): "geofence_request_state",
    (0x7, 0xA): "geofence_send_areas_state",
    (0x7, 0xB): "geofence_send_set_of_msmsts",
}


def rpc_name(method_id, sub_id):
    return ESW_RPC_METHODS.get((method_id, sub_id),
                                "unknown(%#x,%#x)" % (method_id, sub_id))
