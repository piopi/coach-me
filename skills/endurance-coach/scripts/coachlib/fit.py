"""Minimal FIT (Garmin Flexible and Interoperable Data Transfer) encoder and decoder, stdlib only.

Encoder: workout files (file_id + workout + workout_step messages), enough for watches and
apps that import structured workouts (Garmin Connect, COROS, Wahoo, Suunto, intervals.icu,
TrainingPeaks). Decoder: any FIT file, generic (definitions, compressed timestamps,
developer fields, both endiannesses), verifying header and file CRCs. gap.py reads records
with it; tests round-trip encoded workouts through it.
"""
import struct

FIT_EPOCH = 631065600  # 1989-12-31T00:00:00Z in unix seconds

# global message numbers
FILE_ID, RECORD, WORKOUT, WORKOUT_STEP = 0, 20, 26, 27

# base types: code -> (struct char, size, invalid)
BASE = {
    0x00: ("B", 1, 0xFF), 0x01: ("b", 1, 0x7F), 0x02: ("B", 1, 0xFF), 0x83: ("h", 2, 0x7FFF),
    0x84: ("H", 2, 0xFFFF), 0x85: ("i", 4, 0x7FFFFFFF), 0x86: ("I", 4, 0xFFFFFFFF),
    0x07: ("s", 1, None), 0x88: ("f", 4, None), 0x89: ("d", 8, None), 0x0A: ("B", 1, 0x00),
    0x8B: ("H", 2, 0x0000), 0x8C: ("I", 4, 0x00000000), 0x0D: ("B", 1, None),
    0x8E: ("q", 8, 0x7FFFFFFFFFFFFFFF), 0x8F: ("Q", 8, 0xFFFFFFFFFFFFFFFF), 0x90: ("Q", 8, 0),
}
ENUM, UINT8, UINT16, UINT32, STRING, UINT32Z = 0x00, 0x02, 0x84, 0x86, 0x07, 0x8C

# profile enums used by workouts
SPORT = {"generic": 0, "running": 1, "cycling": 2, "swimming": 5, "training": 10, "walking": 11, "hiking": 17}
SUB_SPORT = {"generic": 0, "trail": 3, "indoor_cycling": 6, "lap_swimming": 17, "open_water": 18,
             "flexibility_training": 19, "strength_training": 20}
DURATION = {"time": 0, "distance": 1, "open": 5, "repeat_until_steps_cmplt": 6}
TARGET = {"speed": 0, "heart_rate": 1, "open": 2, "cadence": 3, "power": 4}
INTENSITY = {"active": 0, "rest": 1, "warmup": 2, "cooldown": 3, "recovery": 4, "interval": 5}

_CRC_TABLE = [0x0000, 0xCC01, 0xD801, 0x1400, 0xF001, 0x3C00, 0x2800, 0xE401,
              0xA001, 0x6C00, 0x7800, 0xB401, 0x5000, 0x9C01, 0x8801, 0x4400]


def crc16(data, crc=0):
    for byte in data:
        tmp = _CRC_TABLE[crc & 0xF]
        crc = (crc >> 4) & 0x0FFF
        crc = crc ^ tmp ^ _CRC_TABLE[byte & 0xF]
        tmp = _CRC_TABLE[crc & 0xF]
        crc = (crc >> 4) & 0x0FFF
        crc = crc ^ tmp ^ _CRC_TABLE[(byte >> 4) & 0xF]
    return crc


def _fixed_string(text, size):
    raw = (text or "").encode("utf-8")
    while len(raw) > size - 1:  # leave room for the null, don't split a UTF-8 sequence
        text = text[:-1]
        raw = text.encode("utf-8")
    return raw + b"\x00" * (size - len(raw))


class FitWriter:
    """Write messages with one definition per (local type). Little-endian."""

    def __init__(self):
        self.body = bytearray()
        self.defs = {}  # global num -> (local, fields)

    def define(self, local, global_num, fields):
        """fields: list of (field_num, size, base_type)."""
        self.body += struct.pack("<BBBHB", 0x40 | local, 0, 0, global_num, len(fields))
        for num, size, base in fields:
            self.body += struct.pack("<BBB", num, size, base)
        self.defs[global_num] = (local, fields)

    def write(self, global_num, values):
        """values: dict field_num -> int or str; missing fields are written as invalid."""
        local, fields = self.defs[global_num]
        self.body.append(local)
        for num, size, base in fields:
            v = values.get(num)
            if base == STRING:
                self.body += _fixed_string(v, size)
                continue
            char, _sz, invalid = BASE[base]
            self.body += struct.pack("<" + char, invalid if v is None else v)

    def to_bytes(self, profile_version=2132):
        header = struct.pack("<BBHI4s", 14, 0x20, profile_version, len(self.body), b".FIT")
        header += struct.pack("<H", crc16(header))
        data = header + bytes(self.body)
        return data + struct.pack("<H", crc16(data))


def encode_workout(name, sport, sub_sport, steps, time_created_unix, serial=1):
    """Build a FIT workout file.

    steps: list of dicts with FIT-level values:
      name, notes, duration_type, duration_value, target_type, target_value,
      low, high, intensity  (any may be None -> invalid)
    Returns bytes.
    """
    w = FitWriter()
    w.define(0, FILE_ID, [(0, 1, ENUM), (1, 2, UINT16), (2, 2, UINT16), (3, 4, UINT32Z), (4, 4, UINT32)])
    w.write(FILE_ID, {0: 5, 1: 255, 2: 0, 3: serial, 4: max(0, int(time_created_unix) - FIT_EPOCH)})
    w.define(1, WORKOUT, [(8, 32, STRING), (4, 1, ENUM), (11, 1, ENUM), (6, 2, UINT16)])
    w.write(WORKOUT, {8: name, 4: SPORT[sport], 11: SUB_SPORT[sub_sport], 6: len(steps)})
    w.define(2, WORKOUT_STEP, [(254, 2, UINT16), (0, 24, STRING), (1, 1, ENUM), (2, 4, UINT32), (3, 1, ENUM),
                               (4, 4, UINT32), (5, 4, UINT32), (6, 4, UINT32), (7, 1, ENUM), (8, 64, STRING)])
    for i, s in enumerate(steps):
        w.write(WORKOUT_STEP, {254: i, 0: s.get("name"), 1: s.get("duration_type"), 2: s.get("duration_value"),
                               3: s.get("target_type"), 4: s.get("target_value"), 5: s.get("low"),
                               6: s.get("high"), 7: s.get("intensity"), 8: s.get("notes")})
    return w.to_bytes()


def decode(data):
    """Decode a FIT file. Returns a list of (global_num, {field_num: value}).

    Invalid values are omitted, strings are decoded, multi-value fields come back as tuples.
    Raises ValueError on a bad header, truncated data or CRC mismatch.
    """
    if len(data) < 12:
        raise ValueError("too short to be a FIT file")
    hsize = data[0]
    if hsize not in (12, 14) or data[8:12] != b".FIT":
        raise ValueError("not a FIT file (bad header)")
    data_size = struct.unpack_from("<I", data, 4)[0]
    if hsize == 14:
        hcrc = struct.unpack_from("<H", data, 12)[0]
        if hcrc not in (0, crc16(data[:12])):
            raise ValueError("header CRC mismatch")
    end = hsize + data_size
    if len(data) < end + 2:
        raise ValueError("truncated FIT file")
    if struct.unpack_from("<H", data, end)[0] != crc16(data[:end]):
        raise ValueError("file CRC mismatch")
    pos, defs, last_ts, out = hsize, {}, None, []
    while pos < end:
        h = data[pos]
        pos += 1
        ts = None
        if h & 0x80:  # compressed timestamp data message
            local, offset = (h >> 5) & 0x03, h & 0x1F
            if last_ts is not None:
                ts = last_ts + ((offset - last_ts) & 0x1F)
        elif h & 0x40:  # definition
            local, has_dev = h & 0x0F, h & 0x20
            endian = "<" if data[pos + 1] == 0 else ">"
            gnum = struct.unpack_from(endian + "H", data, pos + 2)[0]
            n = data[pos + 4]
            pos += 5
            fields = [tuple(data[pos + 3 * i: pos + 3 * i + 3]) for i in range(n)]
            pos += 3 * n
            dev = 0
            if has_dev:
                nd = data[pos]
                pos += 1
                dev = sum(data[pos + 3 * i + 1] for i in range(nd))
                pos += 3 * nd
            defs[local] = (gnum, endian, fields, dev)
            continue
        else:
            local = h & 0x0F
        if local not in defs:
            raise ValueError(f"data message for undefined local type {local} at byte {pos - 1}")
        gnum, endian, fields, dev = defs[local]
        vals = {}
        for num, size, base in fields:
            raw = data[pos:pos + size]
            pos += size
            code = base if base in BASE else (base & 0x9F)
            char, bsize, invalid = BASE.get(code, ("B", 1, None))
            if code == STRING:
                text = raw.split(b"\x00", 1)[0].decode("utf-8", "replace")
                if text:
                    vals[num] = text
                continue
            if code == 0x0D or size % bsize:
                vals[num] = bytes(raw)
                continue
            count = size // bsize
            items = struct.unpack(endian + char * count, raw)
            items = tuple(x for x in items if invalid is None or x != invalid)
            if not items:
                continue
            vals[num] = items[0] if count == 1 else items
        pos += dev
        if 253 in vals:
            last_ts = vals[253]
        elif ts is not None:
            vals[253] = ts
            last_ts = ts
        out.append((gnum, vals))
    return out
