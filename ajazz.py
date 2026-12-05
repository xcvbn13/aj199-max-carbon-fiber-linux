#!/usr/bin/env python3
"""Native Linux control tool for AJAZZ AJ199 Max Carbon Fiber.

Implements the vendor "A" protocol used by https://ajazz.yjx2012.com/
for the product "AJAZZ Mouse MAX" (firmware 20250830111206...).

No third-party Python packages. Talks to /dev/hidraw directly.
Only touches the vendor interface (usage page 0xFF01, usage 0x10).
"""

import argparse
import glob
import json
import os
import select
import struct
import sys
import time

VENDOR_USB = 0xA8A4      # cable
VENDOR_24G = 0xA8A5      # 2.4 GHz receiver
PRODUCT_ID = 0x2266
REPORT_ID = 0x00
REPORT_LEN = 64

# Report descriptor prefix of the vendor control collection.
VENDOR_DESC = bytes.fromhex("06 01 ff 09 10")

RATES = {125: 0, 250: 1, 500: 2, 1000: 3}
RATE_LABELS = {v: k for k, v in RATES.items()}
LIGHTS = {
    "off": 0, "red": 1, "green": 2, "blue": 3, "cyan": 4,
    "yellow": 5, "purple": 6, "white": 7, "flash": 8, "breathing": 9,
}
LIGHT_LABELS = {v: k for k, v in LIGHTS.items()}
SENSOR = {"angle-snap": 0x01, "ripple": 0x10, "motion-sync": 0x20}

# Macro storage: 64-byte pointer table + 4 magic bytes + 4-byte action records.
MACRO_MAGIC = bytes((0, 0, 128, 0))
MACRO_MAX = 32
MACRO_BUTTONS = {"left": 1, "right": 2, "middle": 4, "back": 8, "forward": 16}
MODIFIER_HID = {"ctrl": 0xE0, "shift": 0xE1, "alt": 0xE2, "win": 0xE3}

MOUSE_KEYS = {
    "left": (32, 1, 0, 0),
    "right": (32, 2, 0, 0),
    "middle": (32, 4, 0, 0),
    "back": (32, 8, 0, 0),
    "forward": (32, 16, 0, 0),
    "dpi": (33, 85, 0, 0),
    "wheelup": (33, 56, 1, 0),
    "wheeldown": (33, 56, 255, 0),
}
MEDIA_KEYS = {
    "mute": (48, 226, 0, 0),
    "volumeup": (48, 233, 0, 0),
    "volumedown": (48, 234, 0, 0),
    "play": (48, 205, 0, 0),
    "next": (48, 181, 0, 0),
    "prev": (48, 182, 0, 0),
    "stop": (48, 183, 0, 0),
}
MODS = {"ctrl": 1, "shift": 2, "alt": 4, "win": 8, "super": 8, "meta": 8}

# HID keyboard usage IDs (same table the vendor site ships).
KEYCODES = {
    "enter": 0x28, "esc": 0x29, "backspace": 0x2A, "tab": 0x2B,
    "space": 0x2C, "minus": 0x2D, "equal": 0x2E, "leftbrace": 0x2F,
    "rightbrace": 0x30, "backslash": 0x31, "semicolon": 0x33,
    "quote": 0x34, "grave": 0x35, "comma": 0x36, "dot": 0x37,
    "slash": 0x38, "capslock": 0x39, "printscreen": 0x46,
    "scrolllock": 0x47, "pause": 0x48, "insert": 0x49, "home": 0x4A,
    "pageup": 0x4B, "delete": 0x4C, "end": 0x4D, "pagedown": 0x4E,
    "right": 0x4F, "left": 0x50, "down": 0x51, "up": 0x52,
    "numlock": 0x53, "menu": 0x65,
}
for i, ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
    KEYCODES[ch] = 0x04 + i
for i, ch in enumerate("123456789"):
    KEYCODES[ch] = 0x1E + i
KEYCODES["0"] = 0x27
for i in range(12):
    KEYCODES[f"f{i + 1}"] = 0x3A + i


class Device:
    def __init__(self, path=None):
        self.path = path or find_device()
        if not self.path:
            raise SystemExit(
                "AJAZZ receiver not found. Plug in the 2.4 GHz dongle or "
                "pass --device /dev/hidrawN."
            )
        self.fd = os.open(self.path, os.O_RDWR | os.O_NONBLOCK)

    @property
    def wired(self):
        """True when this control node belongs to the USB cable interface."""
        try:
            text = open(
                f"/sys/class/hidraw/{os.path.basename(self.path)}/device/uevent",
                encoding="ascii", errors="ignore",
            ).read()
        except OSError:
            return False
        return f"HID_ID=0003:{VENDOR_USB:08X}:{PRODUCT_ID:08X}" in text

    def close(self):
        os.close(self.fd)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def send(self, payload, expect=None, timeout=1.0):
        """Write a command (payload starts with 0x55) and collect replies."""
        frame = bytearray(65)
        frame[0] = REPORT_ID
        for i, byte in enumerate(payload[:64]):
            frame[i + 1] = byte & 0xFF
        os.write(self.fd, bytes(frame))
        replies = []
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            ready, _, _ = select.select([self.fd], [], [], 0.05)
            if not ready:
                continue
            try:
                data = os.read(self.fd, REPORT_LEN)
            except BlockingIOError:
                continue
            if not data:
                continue
            replies.append(data)
            if expect is None:
                break
            if len(data) > 1 and data[0] == 0xAA and data[1] == expect:
                break
        return replies

    # ---- protocol A commands -------------------------------------------------

    def firmware(self):
        r = self.send([0x55, 0x52, 0x01, 0x00, 0x1A], expect=0x52)
        for d in r:
            if len(d) >= 23 and d[0] == 0xAA and d[1] == 0x52 and d[8] != 0:
                return d[9:23].decode("ascii", "replace").strip()
        return ""

    def version(self):
        r = self.send([0x55, 0x03], expect=0x03)
        for d in r:
            if len(d) >= 26 and d[0] == 0xAA and d[1] == 0x03:
                part = [chr(d[i]) if 48 <= d[i] <= 57 else "0" for i in (23, 24, 25)]
                return ".".join(part)
        return ""

    def battery(self):
        r = self.send(
            [0x55, 0x30, 0xA5, 0x0B, 0x2E, 1, 1, 1, 0, 0], expect=0x30
        )
        for d in r:
            if len(d) >= 10 and d[0] == 0xAA and d[1] == 0x30:
                return d[8], d[9]
        return None, None

    def connection(self):
        r = self.send([0x55, 0xED, 0x01, 0x00, 0x03], expect=0xED, timeout=0.5)
        for d in r:
            if len(d) >= 9 and d[0] == 0xAA and d[1] == 0xED:
                return d[8]
        return None

    def config(self):
        r = self.send(
            [0x55, 0x0E, 0xA5, 0x0B, 0x30, 1, 1, 1], expect=0x0E
        )
        for d in r:
            if len(d) >= 54 and d[0] == 0xAA and d[1] == 0x0E:
                if d[13:25] == b"\xff" * 12:
                    raise RuntimeError(
                        "mouse is asleep/offline - move it, then retry"
                    )
                return decode_config(d)
        raise RuntimeError("no config reply")

    def set_config(self, cfg):
        self.send(encode_config(cfg), expect=0x0F, timeout=0.5)

    def set_light(self, mode):
        self.send(
            [0x55, 0x21, 0, 0, 0x03, 0, 0, 0, 0, 0, mode], expect=0x21, timeout=0.5
        )

    def keys(self):
        r = self.send(
            [0x55, 0x08, 0xA5, 0x0B, 0x20, 0, 0, 0, 0, 0, 0], expect=0x08
        )
        for d in r:
            if len(d) >= 32 and d[0] == 0xAA and d[1] == 0x08:
                return [tuple(d[8 + 4 * i:12 + 4 * i]) for i in range(6)]
        raise RuntimeError("no key reply")

    def set_keys(self, keys):
        self.send(encode_keys(keys), expect=0x09, timeout=0.5)

    def set_macros(self, macros):
        blob = encode_macros(macros)
        for off in range(0, len(blob), 56):
            chunk = blob[off:off + 56]
            fields = [len(chunk), off & 0xFF, (off >> 8) & 0xFF, 0]
            checksum = sum(fields + list(chunk)) & 0xFF
            self.send([0x55, 0x0D, 0x00, checksum] + fields + list(chunk),
                      expect=0x0D, timeout=0.5)
        self.send([0x55, 0x10, 0xA5, 0x22, 0, 0, 0, 5],
                  expect=0x10, timeout=0.5)


def find_device():
    """Find vendor control hidraw node for the receiver or cable.

    When plugged in over USB both the dongle and the cable expose a control
    node; the cable is the live one, so prefer it over the receiver.
    """
    candidates = {VENDOR_USB: None, VENDOR_24G: None}
    for uevent in sorted(glob.glob("/sys/class/hidraw/hidraw*/device/uevent")):
        text = open(uevent, encoding="ascii", errors="ignore").read()
        vendor = next((
            v for v in (VENDOR_USB, VENDOR_24G)
            if f"HID_ID=0003:{v:08X}:{PRODUCT_ID:08X}" in text
        ), None)
        if vendor is None:
            continue
        try:
            desc = open(
                os.path.join(os.path.dirname(uevent), "report_descriptor"), "rb"
            ).read()
        except OSError:
            continue
        if desc.startswith(VENDOR_DESC) and candidates[vendor] is None:
            candidates[vendor] = "/dev/" + uevent.split("/")[-3]
    return candidates[VENDOR_USB] or candidates[VENDOR_24G]


def le16(lo, hi):
    return lo | (hi << 8)


def decode_config(d):
    return {
        "light_mode": d[9],
        "rate_index": d[10] - 1,
        "rate": RATE_LABELS.get(d[10] - 1, d[10] - 1),
        "dpi_count": d[11],
        "dpi_index": max(d[12] - 1, 0),
        "dpi": [le16(d[13 + 2 * i], d[14 + 2 * i]) for i in range(6)],
        "scroll_flag": d[48],
        "lod": d[49],
        "sensor_flag": d[50],
        "debounce": d[51],
        "sleep_minutes": d[52],
        "highspeed": d[53],
    }


def encode_config(cfg):
    t = [0] * 65
    t[1:6] = [0x55, 0x0F, 0xAE, 0x0A, 0x30]
    t[6] = t[7] = t[8] = 1
    t[9] = 0
    t[10] = cfg["light_mode"]
    t[11] = cfg["rate_index"] + 1
    t[12] = cfg["dpi_count"]
    t[13] = cfg["dpi_index"] + 1
    for i, value in enumerate(cfg["dpi"]):
        t[14 + 2 * i] = value & 0xFF
        t[15 + 2 * i] = (value >> 8) & 0xFF
    t[49] = cfg["scroll_flag"]
    t[50] = cfg["lod"]
    t[51] = cfg["sensor_flag"]
    t[52] = cfg["debounce"]
    t[53] = cfg["sleep_minutes"]
    t[54] = cfg["highspeed"]
    # AJAZZ Mouse MAX has no wakeup flags; vendor compose functions are no-ops.
    t[55] = t[56] = 0
    return bytes(t[1:])


def encode_keys(keys):
    payload = [0] * 64
    payload[0:5] = [0x55, 0x09, 0xA5, 0x22, 0x20]
    fixed = {
        8: (32, 1, 0, 0), 12: (32, 2, 0, 0), 16: (32, 4, 0, 0),
        20: (32, 8, 0, 0), 24: (32, 16, 0, 0), 28: (33, 85, 0, 0),
        32: (33, 56, 1, 0), 36: (33, 56, 255, 0), 52: (33, 97, 0, 0),
    }
    for off, key in fixed.items():
        payload[off:off + 4] = list(key)
    for i in range(5):
        payload[8 + 4 * i:12 + 4 * i] = list(keys[i])
    return payload


def parse_binding(text):
    text = text.strip().lower()
    if text in MOUSE_KEYS:
        return MOUSE_KEYS[text]
    if text.startswith("media:"):
        name = text.split(":", 1)[1]
        if name in MEDIA_KEYS:
            return MEDIA_KEYS[name]
        raise ValueError(f"unknown media key: {name}")
    if text.startswith("macro:"):
        body = text.split(":", 1)[1]
        cycle = 1
        if "x" in body:
            body, cycle = body.split("x", 1)
        try:
            index = int(body)
            cycle = int(cycle)
        except ValueError:
            raise ValueError("macro binding must look like macro:0 or macro:0x3")
        if not 0 <= index < MACRO_MAX:
            raise ValueError(f"macro index must be 0..{MACRO_MAX - 1}")
        return (112, index, max(1, cycle), 0)
    parts = text.split("+")
    mods = 0
    for part in parts[:-1]:
        if part not in MODS:
            raise ValueError(f"unknown modifier: {part}")
        mods |= MODS[part]
    key = parts[-1]
    if key not in KEYCODES:
        raise ValueError(f"unknown key: {key}")
    return (16, mods, KEYCODES[key], 0)


def binding_name(key):
    for name, value in MOUSE_KEYS.items():
        if tuple(key) == value:
            return name
    for name, value in MEDIA_KEYS.items():
        if tuple(key) == value:
            return "media:" + name
    t, mod, code, _ = key
    if t == 112:
        return f"macro:{mod}" + (f"x{code}" if code > 1 else "")
    if t != 16:
        return f"raw:{t},{mod},{code}"
    base = next((n for n, c in KEYCODES.items() if c == code), f"0x{code:02x}")
    prefix = [n for n, bit in (("ctrl", 1), ("shift", 2), ("alt", 4), ("win", 8))
              if mod & bit]
    return "+".join(prefix + [base])


def macro_events_to_records(actions):
    """Flatten action list into vendor 4-byte records, folding waits."""
    records = []
    pending = 0
    for action in actions:
        if action.get("kind") == "delay":
            if records:
                records[-1]["delay"] += int(action.get("ms", 0))
            else:
                pending += int(action.get("ms", 0))
            continue
        records.append({
            "delay": pending,
            "kind": action.get("kind", "key"),
            "code": int(action["code"]),
            "down": bool(action.get("down", True)),
        })
        pending = 0
    return records


def encode_macros(macros):
    """Encode macro list to the vendor 4096-byte macro blob."""
    header = bytearray(64)
    data = bytearray()
    for index, macro in enumerate(macros[:MACRO_MAX]):
        records = macro_events_to_records(macro.get("actions", []))
        if not records:
            continue
        header[2 * index:2 * index + 2] = struct.pack("<H", 68 + len(data))
        for i, rec in enumerate(records):
            last = 1 if i == len(records) - 1 else 0
            down = 1 if rec["down"] else 0
            code = rec["code"]
            if code >= 224:
                kind = 1
                payload = 1 << (code & 15)
            elif rec["kind"] == "mouse":
                kind = 3
                payload = code
            else:
                kind = 2
                payload = code
            flags = kind | (down << 6) | (last << 7)
            delay = rec["delay"] or 2
            data += struct.pack("<HBB", delay & 0xFFFF, flags, payload & 0xFF)
    if len(data) > 4096 - 68:
        raise ValueError("macro data too large for onboard memory")
    return bytes(header) + MACRO_MAGIC + bytes(data)


def macro_to_script(macro):
    lines = [f"name {macro.get('name', 'macro')}",
             f"cycle {macro.get('cycle', 1)}"]
    names = {v: k for k, v in KEYCODES.items()}
    for action in macro.get("actions", []):
        kind = action.get("kind")
        if kind == "delay":
            lines.append(f"wait {int(action.get('ms', 0))}")
        elif kind == "mouse":
            name = next((n for n, b in MACRO_BUTTONS.items()
                         if b == action.get("code")), "left")
            lines.append(f"mouse {name} {'down' if action.get('down') else 'up'}")
        else:
            code = int(action.get("code", 0))
            name = next((n for n, v in MODIFIER_HID.items() if v == code), None)
            name = name or names.get(code, f"0x{code:02x}")
            lines.append(f"key {name} {'down' if action.get('down') else 'up'}")
    return "\n".join(lines)


def parse_macro_script(text):
    macro = {"name": "macro", "cycle": 1, "actions": []}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        word, _, rest = line.partition(" ")
        word = word.lower()
        rest = rest.strip()
        if word == "name":
            macro["name"] = rest or "macro"
        elif word == "cycle":
            macro["cycle"] = max(1, int(rest or 1))
        elif word in ("wait", "delay"):
            macro["actions"].append({"kind": "delay", "ms": max(0, int(rest or 0))})
        elif word == "key":
            parts = rest.split()
            if len(parts) != 2:
                raise ValueError(f"bad key line: {line}")
            name, state = parts[0].lower(), parts[1].lower()
            code = MODIFIER_HID.get(name) or KEYCODES.get(name)
            if code is None:
                raise ValueError(f"unknown key: {name}")
            macro["actions"].append(
                {"kind": "key", "code": code, "down": state == "down"})
        elif word == "mouse":
            parts = rest.split()
            if len(parts) != 2 or parts[0].lower() not in MACRO_BUTTONS:
                raise ValueError(f"bad mouse line: {line}")
            macro["actions"].append({
                "kind": "mouse",
                "code": MACRO_BUTTONS[parts[0].lower()],
                "down": parts[1].lower() == "down",
            })
        else:
            raise ValueError(f"unknown macro line: {line}")
    return macro


def load_macros(path):
    try:
        with open(path, encoding="utf-8") as handle:
            macros = json.load(handle)
    except FileNotFoundError:
        return []
    return macros if isinstance(macros, list) else []


def save_macros(path, macros):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(macros, handle, indent=2)
        handle.write("\n")


def print_config(cfg, keys):
    print(f"polling rate : {cfg['rate']} Hz")
    print(f"DPI profiles : {', '.join(map(str, cfg['dpi']))}")
    print(f"active DPI   : #{cfg['dpi_index'] + 1} ({cfg['dpi'][cfg['dpi_index']]} DPI)")
    print(f"LOD          : {cfg['lod']} mm")
    print(f"light mode   : {LIGHT_LABELS.get(cfg['light_mode'], cfg['light_mode'])}")
    print(f"sleep        : {cfg['sleep_minutes']} min"
          + (" (never)" if cfg['sleep_minutes'] == 0 else ""))
    print(f"debounce     : {cfg['debounce']} ms")
    flags = [name for name, bit in SENSOR.items() if cfg["sensor_flag"] & bit]
    print(f"sensor       : {', '.join(flags) or 'none'}")
    print(f"high speed   : {'on' if cfg['highspeed'] & 1 else 'off'}")
    labels = ["left", "right", "middle", "back", "forward", "dpi"]
    print("buttons      : " + ", ".join(
        f"{name}={binding_name(key)}" for name, key in zip(labels, keys)
    ))


def cmd_info(dev):
    fw = dev.firmware()
    ver = dev.version()
    level, charging = dev.battery()
    link = dev.connection()
    print(f"device       : {dev.path}")
    print(f"firmware id  : {fw or 'unknown (mouse asleep/offline?)'}")
    if ver:
        print(f"firmware ver : {ver}")
    if level is not None:
        state = "charging" if charging else "discharging"
        print(f"battery      : {level}% ({state})")
    if link is not None:
        if dev.wired:
            state = "wired"
        elif link == 2:
            state = "online"
        else:
            state = "mouse asleep/offline"
        print(f"link status  : {link} ({state})")
    print("protocol     : A (vendor WebHID, usage page 0xFF01)")


def cmd_get(dev, as_json=False):
    cfg = dev.config()
    keys = dev.keys()
    if as_json:
        print(json.dumps({"config": cfg,
                          "buttons": [binding_name(k) for k in keys]}, indent=2))
    else:
        print_config(cfg, keys)


def cmd_set(dev, args):
    changed = False
    cfg = dev.config()

    if args.dpi:
        values = [int(v) for v in args.dpi.split(",")]
        if len(values) > 6 or not values:
            raise SystemExit("--dpi needs 1..6 comma-separated values")
        if any(v < 50 or v > 12000 or v % 50 for v in values):
            raise SystemExit("DPI must be 50..12000 in steps of 50")
        cfg["dpi"] = values + cfg["dpi"][len(values):]
        changed = True

    if args.active is not None:
        if not 1 <= args.active <= 6:
            raise SystemExit("--active must be 1..6")
        cfg["dpi_index"] = args.active - 1
        changed = True

    if args.rate is not None:
        if args.rate not in RATES:
            raise SystemExit("--rate must be 125, 250, 500 or 1000")
        cfg["rate_index"] = RATES[args.rate]
        cfg["rate"] = args.rate
        changed = True

    if args.lod is not None:
        if args.lod not in (1, 2):
            raise SystemExit("--lod must be 1 or 2")
        cfg["lod"] = args.lod
        changed = True

    for name, bit in SENSOR.items():
        flag = getattr(args, name.replace("-", "_"))
        if flag is not None:
            if flag:
                cfg["sensor_flag"] |= bit
            else:
                cfg["sensor_flag"] &= ~bit
            changed = True

    if args.light is not None:
        mode = LIGHTS.get(args.light.lower())
        if mode is None:
            if not args.light.isdigit() or not 0 <= int(args.light) <= 9:
                raise SystemExit("--light: " + ", ".join(LIGHTS))
            mode = int(args.light)
        cfg["light_mode"] = mode
        dev.set_light(mode)
        changed = True

    if args.sleep is not None:
        if not 0 <= args.sleep <= 100:
            raise SystemExit("--sleep must be 0..100 minutes (0 = never)")
        cfg["sleep_minutes"] = args.sleep
        changed = True

    if args.debounce is not None:
        if not 0 <= args.debounce <= 20:
            raise SystemExit("--debounce must be 0..20 ms")
        cfg["debounce"] = args.debounce
        changed = True

    if args.highspeed is not None:
        cfg["highspeed"] = 1 if args.highspeed else 0
        changed = True

    if not changed:
        raise SystemExit("nothing to set; see --help")

    dev.set_config(cfg)
    cfg = dev.config()
    print_config(cfg, dev.keys())


def cmd_keys(dev):
    keys = dev.keys()
    for i, key in enumerate(keys):
        print(f"{i}: {binding_name(key)}  raw={key}")


def cmd_bind(dev, index, value):
    if not 1 <= index <= 4:
        raise SystemExit("only button indexes 1..4 are remappable (0 = left click)")
    dev.config()  # refuse to write while the mouse is asleep/offline
    key = parse_binding(value)
    keys = dev.keys()
    keys[index] = key
    dev.set_keys(keys)
    print(f"button {index} -> {binding_name(key)}")


def cmd_battery(dev):
    level, charging = dev.battery()
    if level is None:
        raise SystemExit("no battery reply (wired mode?)")
    print(f"{level}% {'charging' if charging else 'discharging'}")


def cmd_macro(dev, path):
    macros = load_macros(path)
    if not macros:
        raise SystemExit(f"no macros found in {path}")
    for macro in macros:
        if isinstance(macro.get("script"), str):
            parsed = parse_macro_script(macro["script"])
            macro["actions"] = parsed["actions"]
    dev.config()  # refuse to write while the mouse is asleep/offline
    blob = encode_macros(macros)
    dev.set_macros(macros)
    print(f"uploaded {len(macros)} macro(s), {len(blob)} bytes from {path}")


SAMPLE = bytes.fromhex(
    "aa 0e a5 26 2e 01 01 01 00 09 04 06 02 90 01 26 02 b0 04 "
    "40 06 60 09 80 0c 00 00 00 00 00 00 00 00 00 00 00 00 00 00 "
    "00 00 00 00 00 00 00 00 00 00 01 31 03 03 00 00 00 00 00 00 "
    "00 00 00 00"
)


def self_check():
    cfg = decode_config(SAMPLE)
    assert cfg["light_mode"] == 9
    assert cfg["rate"] == 1000 and cfg["dpi_index"] == 1
    assert cfg["dpi"] == [400, 550, 1200, 1600, 2400, 3200]
    assert cfg["lod"] == 1 and cfg["debounce"] == 3
    assert cfg["sensor_flag"] == 49 and cfg["sleep_minutes"] == 3
    encoded = encode_config(cfg)
    assert len(encoded) == 64
    assert encoded[0:5] == bytes([0x55, 0x0F, 0xAE, 0x0A, 0x30])
    assert encoded[9] == 9 and encoded[10] == 4 and encoded[12] == 2
    assert struct.unpack("<H", encoded[13:15])[0] == 400
    assert encoded[48] == 0 and encoded[49] == 1 and encoded[50] == 49
    assert parse_binding("left") == (32, 1, 0, 0)
    assert parse_binding("media:volumeup") == (48, 233, 0, 0)
    assert parse_binding("ctrl+shift+c") == (16, 3, 6, 0)
    assert binding_name((16, 3, 6, 0)) == "ctrl+shift+c"
    assert parse_binding("macro:2x3") == (112, 2, 3, 0)
    assert binding_name((112, 2, 3, 0)) == "macro:2x3"
    script = "name Test\ncycle 2\nkey a down\nwait 40\nkey a up"
    macro = parse_macro_script(script)
    assert macro["name"] == "Test" and macro["cycle"] == 2
    assert macro["actions"][0] == {"kind": "key", "code": 0x04, "down": True}
    blob = encode_macros([macro])
    assert blob[:2] == struct.pack("<H", 68)
    assert blob[64:68] == MACRO_MAGIC
    assert blob[68:72] == bytes([40, 0, 0x42, 0x04])
    assert blob[72:76] == bytes([2, 0, 0x82, 0x04])
    assert macro_to_script(macro).startswith("name Test")
    keys = [(32, 1, 0, 0), (112, 0, 1, 0), (32, 4, 0, 0),
            (32, 8, 0, 0), (32, 16, 0, 0), (33, 85, 0, 0)]
    enc = encode_keys(keys)
    assert enc[12:16] == [112, 0, 1, 0]
    assert enc[28:32] == [33, 85, 0, 0]
    print("self-check OK")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Control AJAZZ AJ199 Max Carbon Fiber on Linux (protocol A)."
    )
    parser.add_argument("--device", help="hidraw node (default: auto-detect)")
    parser.add_argument("--self-check", action="store_true",
                        help="run parser/encoder checks without hardware")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("info", help="firmware, battery, link")
    get = sub.add_parser("get", help="dump current settings")
    get.add_argument("--json", action="store_true")

    setp = sub.add_parser("set", help="change settings (unspecified kept)")
    setp.add_argument("--dpi", help="1..6 values, e.g. 800,1600,3200,6400")
    setp.add_argument("--active", type=int, help="active profile 1..6")
    setp.add_argument("--rate", type=int, choices=sorted(RATES))
    setp.add_argument("--lod", type=int, choices=(1, 2))
    setp.add_argument("--light", help=", ".join(LIGHTS))
    setp.add_argument("--sleep", type=int, help="minutes, 0=never")
    setp.add_argument("--debounce", type=int, help="0..20 ms")
    setp.add_argument("--highspeed", action=argparse.BooleanOptionalAction)
    for name in SENSOR:
        setp.add_argument("--" + name, action=argparse.BooleanOptionalAction)

    sub.add_parser("keys", help="list button bindings")
    bind = sub.add_parser("bind", help="remap one button")
    bind.add_argument("index", type=int, help="1=right 2=middle 3=back 4=forward")
    bind.add_argument("binding", help="left|right|middle|back|forward|dpi|wheelup|"
                                      "wheeldown|media:NAME|ctrl+shift+c|f5|...")
    sub.add_parser("battery", help="battery level")
    mac = sub.add_parser("macro", help="upload macros from a JSON file")
    mac.add_argument("file", nargs="?", default="macros.json")
    sub.add_parser("gui", help="launch the GTK4 configurator")

    args = parser.parse_args(argv)
    if args.self_check:
        self_check()
        return
    if not args.command:
        parser.print_help()
        return
    if args.command == "gui":
        import ajazz_gui
        ajazz_gui.main()
        return

    with Device(args.device) as dev:
        try:
            if args.command == "info":
                cmd_info(dev)
            elif args.command == "get":
                cmd_get(dev, args.json)
            elif args.command == "set":
                cmd_set(dev, args)
            elif args.command == "keys":
                cmd_keys(dev)
            elif args.command == "bind":
                cmd_bind(dev, args.index, args.binding)
            elif args.command == "battery":
                cmd_battery(dev)
            elif args.command == "macro":
                cmd_macro(dev, args.file)
        except (RuntimeError, ValueError, OSError) as exc:
            raise SystemExit(str(exc))


if __name__ == "__main__":
    main()
