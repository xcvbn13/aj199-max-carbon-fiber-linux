# AJAZZ AJ199 MAX Carbon Fiber Driver

Native Linux utility for the AJAZZ AJ199 Max Carbon Fiber mouse, reconstructed
from the vendor WebHID app at <https://ajazz.yjx2012.com/>.

Tested on CachyOS, kernel 7.3.7, with the 2.4 GHz receiver.

## What the website is

- Next.js single-page app, no account and no cloud calls for device settings.
- Settings are sent from the browser through **WebHID** (`navigator.hid`).
- Two unrelated protocol families exist:
  - **A** — older/generic AJAZZ mice, config UI at `/ajazz-2012a/detail.html`
  - **C** — newer models, config UI at `/ajazz-2012c/detail.html`
- The site maps a USB VID/PID and firmware ID to one of those UIs.

## This mouse

| Item | Value |
|---|---|
| Receiver | `a8a5:2266` “YJX-CHIP AJAZZ 2.4G” |
| Wired | `a8a4:2266` |
| Firmware ID | `20250830111206` |
| Product entry | `AJAZZ Mouse MAX` (`20250830111206`) |
| Protocol | **A** |
| HID interface | usage page `0xFF01`, usage `0x10`, report ID `0`, 64-byte reports |
| Linux nodes | `hidraw0..2`; the control node is the one whose report descriptor starts `06 01 ff 09 10` |

The web app only talks to that vendor collection. Standard mouse input stays on
the normal HID interfaces, so this tool never grabs or remaps the live pointer
device itself.

## Wire format (protocol A)

Every command is a 64-byte HID output report. On Linux write 65 bytes to
`hidraw`: one leading report-ID byte `0x00`, then the 64-byte report.

```
host -> device:  55 CMD ...            (report[0] = 0x55)
device -> host:  AA CMD ...            (report[0] = 0xAA)
```

Multi-byte values are little-endian. All commands used here were read from the
vendor bundle (`app/detail/page-*.js` plus chunk `870`).

| Action | Report prefix (after `0x55`) | Reply |
|---|---|---|
| firmware ID | `52 01 00 1A` | `AA 52`, ASCII at bytes 9..22 |
| firmware version | `03` | `AA 03`, ASCII digits at 23..25 |
| battery | `30 A5 0B 2E 01 01 01 00 00` | `AA 30`, level at 8, charging at 9 |
| link status | `ED 01 00 03` | `AA ED`, byte 8 (`2` = online) |
| read config | `0E A5 0B 30 01 01 01` | `AA 0E` |
| write config | `0F AE 0A 30 01 01 01 00 ...` | `AA 0F` |
| read buttons | `08 A5 0B 20 00 00 00 00 00 00` | `AA 08` |
| write buttons | `09 A5 22 20 ...` | `AA 09` |
| set light mode | `21 00 00 03 00 00 00 00 00 MM` | `AA 21` |

### Config layout

Read reply and write report use the same layout, but write fields are shifted
by one byte because the write command header is one byte longer.

| Field | Read byte | Write byte |
|---|---|---|
| light mode | 9 | 10 |
| polling-rate index + 1 | 10 | 11 |
| DPI profile count | 11 | 12 |
| active DPI index + 1 | 12 | 13 |
| DPI 1..6 values (uint16 LE) | 13..24 | 14..25 |
| scroll flag | 48 | 49 |
| LOD (1 or 2 mm) | 49 | 50 |
| sensor flags | 50 | 51 |
| debounce ms | 51 | 52 |
| sleep minutes (`0` = never) | 52 | 53 |
| high-speed bit | 53 | 54 |

Polling rate index: `0=125`, `1=250`, `2=500`, `3=1000` Hz.

Sensor flag bits: `0x01` angle snap / line correction, `0x10` ripple control,
`0x20` Motion Sync.

Light modes for this model: `0 off, 1 red, 2 green, 3 blue, 4 cyan,
5 yellow, 6 purple, 7 white, 8 flash, 9 breathing`.

### Button encoding

Buttons are four bytes `(type, code1, code2, code3)`:

- `32` = mouse button: left `1`, right `2`, middle `4`, back `8`, forward `16`
- `33` = mouse function: DPI `85`; wheel up `56,1`; wheel down `56,255`
- `16` = keyboard: `code1` is a modifier mask (Ctrl `1`, Shift `2`, Alt `4`,
  Win `8`), `code2` is the HID keyboard usage ID
- `48` = consumer/media key: `code1` is the consumer usage ID
  (mute `226`, volume up `233`, volume down `234`, play `205`, next `181`,
  previous `182`, stop `183`)

Only buttons 1..4 (right, middle, back, forward) are remappable. Button 0 is
left click and button 5 is the fixed DPI button.

## Install (Arch / AUR)

```sh
# from a published AUR package
yay -S ajazz-aj199-max-carbon-fiber-driver

# or build the PKGBUILD in this repo
makepkg -si
```

Installs `ajazz-max` (GUI), `ajazz-max-cli` (protocol tool), a desktop entry,
the icon and the udev rule. Run `ajazz-max` from the app menu or terminal.
Macros are stored in `~/.config/ajazz-max/macros.json`.

The package declares `replaces`/`conflicts` on the old
`aj199-max-carbon-fiber-linux` package, so upgrading removes the old name
automatically.

## Usage

No pip packages. Needs only Python 3 and a readable `/dev/hidraw*`.

```sh
chmod +x ajazz.py

./ajazz.py info
./ajazz.py get
./ajazz.py get --json
./ajazz.py battery
./ajazz.py keys

./ajazz.py set --rate 1000 --lod 1 --active 2
./ajazz.py set --dpi 800,1600,2400,3200,4800,12000
./ajazz.py set --light breathing --sleep 10 --debounce 4
./ajazz.py set --angle-snap --motion-sync --no-ripple --highspeed

./ajazz.py bind 3 back
./ajazz.py bind 4 media:volumeup
./ajazz.py bind 1 ctrl+shift+c
./ajazz.py bind 4 macro:0        # run macro 0 (see below)
./ajazz.py macro macros.json     # upload macros

./ajazz.py --self-check
```

With the installed package, use `ajazz-max-cli` in place of `./ajazz.py`.

If the mouse is asleep the receiver still answers with placeholders. Move the
mouse, then retry. Settings are written to the mouse/receiver, so they persist
after unplugging.

### GUI

```sh
./ajazz.py gui        # or: ./ajazz_gui.py
```

Desktop window modelled on the vendor site: sidebar with device/status, a top
tab bar, and dark cards.

- **Key remapping** – product photo plus one function picker per remappable
  button (right, middle, backward, forward). Left click and DPI are fixed and
  hidden. The picker is preloaded with the function currently stored on the
  mouse, and offers presets plus any macros you created. Changes apply
  automatically.
- **DPI** – six profile cards (active one highlighted green), a Slow→Fast slider
  and a spin box for the active value, plus *Restore default settings*.
- **Performance** – light mode, roller direction, polling rate, debounce,
  hibernate/never-sleep, sensor toggles (line correction, waveform control,
  motion sync), eSports mode and LOD. Changes apply automatically (debounced).
- **Others** – device summary and the macro list (add/edit/delete/upload).
- **Status** – battery and link are polled every 3 s. While charging the chip
  shows `Charging` (steady red LED) instead of a percentage, matching the
  vendor UI and the mouse manual.

Requires PyGObject/GTK4 (`python-gobject`, `gtk4` on Arch).

### Macros

Macros live in `macros.json` next to the tool (the mouse only keeps the compiled
blob, like the vendor site keeps its own copy in localStorage). Each macro is a
tiny script:

```
name Example
cycle 1
key a down
wait 50
key a up
key ctrl down
key c down
key c up
key ctrl up
mouse left down
mouse left up
```

Accepted lines: `key NAME down|up`, `mouse BUY down|up` (left, right, middle,
back, forward), `wait MS`, `name TEXT`, `cycle N`. Key names use the HID names
in `ajazz.py` (`a`..`z`, `0`..`9`, `f1`..`f12`, `enter`, `esc`, ...) plus the
modifiers `ctrl`, `shift`, `alt`, `win`.

Upload with the GUI's *Upload to mouse* or `./ajazz.py macro macros.json`, then
bind a button with `macro:INDEX` / `macro:INDEXxCYCLES`.

Onboard layout: 64-byte pointer table, a 4-byte marker `00 00 80 00`, then
4-byte action records (delay LE16, flags, code). Chunks go to the mouse with
`55 0D 00 <checksum> <len> <off_lo> <off_hi> 00 <data>` and commit with
`55 10 A5 22 00 00 00 05`. Reading macros back over `55 0C` is not a stable
flash read on this firmware, so the tool treats `macros.json` as the source of
truth.

### Permissions

The AUR package installs the rule to `/usr/lib/udev/rules.d/99-ajazz.rules`, so
no extra step is needed. For a manual checkout, install it yourself:

```sh
sudo install -m644 99-ajazz.rules /etc/udev/rules.d/99-ajazz.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

The tool auto-detects the correct hidraw node by VID/PID and report descriptor.
If both the 2.4 GHz dongle and the USB cable are plugged in, it prefers the
cable (`a8a4`), because the dongle's mouse link reports offline while wired.
Use `--device /dev/hidrawN` to override.

## Not implemented

- Firmware update (vendor OTA class in the bundle).
- Per-zone RGB, if a firmware variant exposes it; protocol A here only has a
  single light-mode byte.
- Reading macros back from the mouse (the vendor UI also keeps its own copy).
- Profiles stored in host software. This model stores one onboard config.

The protocol layer in `ajazz.py` is UI-agnostic; `ajazz_gui.py` is a thin GTK4
front end over the same `Device` class.

## Caveats

Unofficial, reverse-engineered for interoperability with hardware we own.
Writes are not atomic; do not unplug the receiver while a write is in flight.
Tested only against firmware `20250830111206`; other A-protocol models use the
same frame format but different supported fields.

The official site itself works in Chromium/Chrome on Linux because WebHID is
supported there. This tool exists to avoid the browser dependency and to make
the settings scriptable.
