#!/usr/bin/env python3
"""GTK4 configurator for the AJAZZ AJ199 Max Carbon Fiber.

Layout mirrors the vendor web configurator (sidebar + tabbed cards) but uses
the protocol layer in ajazz.py. Macros are edited as small scripts and stored
in macros.json; the mouse keeps the compiled blob.
"""

import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk

import ajazz

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_HOME = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
    os.path.expanduser("~"), ".config")
MACRO_FILE = os.path.join(CONFIG_HOME, "ajazz-max", "macros.json")
RATES = [125, 250, 500, 1000]
LIGHTS = list(ajazz.LIGHTS)
LIGHT_NAMES = {
    "off": "Off", "red": "Static Red", "green": "Static Green",
    "blue": "Static Blue", "cyan": "Static Cyan", "yellow": "Static Yellow",
    "purple": "Static Purple", "white": "Static White",
    "flash": "Colour Flash", "breathing": "Colour Breathing",
}
SENSORS = [
    ("Line correction",
     "Make linear corrections while moving", "angle-snap"),
    ("Waveform control",
     "Reduce wave-like jitter at high speed", "ripple"),
    ("Motion Sync",
     "Synchronise the sensor refresh cycle", "motion-sync"),
]
DEFAULT_CONFIG = {
    "rate_index": 3, "rate": 1000, "dpi_count": 6, "dpi_index": 1,
    "dpi": [400, 800, 1200, 1600, 2400, 3200], "scroll_flag": 0,
    "lod": 1, "sensor_flag": 0x31, "debounce": 3, "sleep_minutes": 3,
    "highspeed": 0, "light_mode": 9,
}
DEFAULT_KEYS = [
    (32, 1, 0, 0), (32, 2, 0, 0), (32, 4, 0, 0),
    (32, 8, 0, 0), (32, 16, 0, 0), (33, 85, 0, 0),
]
BUTTON_NAMES = ["Left", "Right", "Middle", "Backward", "Forward", "DPI"]
PRESETS = [
    "Left click", "Right click", "Middle click", "Backward", "Forward",
    "DPI switch", "Scroll up", "Scroll down", "Volume up", "Volume down",
    "Mute", "Play / pause", "Next track", "Previous track",
]
PRESET_VALUES = [
    "left", "right", "middle", "back", "forward", "dpi", "wheelup",
    "wheeldown", "media:volumeup", "media:volumedown", "media:mute",
    "media:play", "media:next", "media:prev",
]
MACRO_TEMPLATE = "name new macro\ncycle 1\nkey a down\nwait 50\nkey a up"

CSS = """
window { background: #1b1526; color: #e9e6f2; }
label { color: #e6e2f2; }
.sidebar { background: #221a30; border-right: 1px solid #342b46; }
.app-kicker { color: #9d96b2; font-size: 11px; font-weight: 700; }
.app-title { color: #ffffff; font-size: 22px; font-weight: 800; }
.accent { color: #ff5a1f; }
.muted { color: #a29cb3; font-size: 12px; }
.chip { background: #2a2338; color: #e6e2f2; border-radius: 999px;
        padding: 5px 12px; }
.dot { color: #3ddc84; }
.card { background: #2a2338; border-radius: 12px; padding: 16px; }
.card-title { color: #f4f1fc; font-weight: 700; font-size: 14px; }
.hero { background: #251e33; border-radius: 16px; }
.row-title { color: #f4f1fc; font-weight: 600; font-size: 13px; }
.sidebar-item { background: #2a2338; border-left: 3px solid #ff5a1f;
                border-radius: 6px; padding: 10px 12px; color: #ff8a5c;
                font-weight: 600; }
stackswitcher > button { background: transparent; border-radius: 0;
    padding: 10px 14px; color: #c9c3d8; font-weight: 600;
    border-bottom: 2px solid transparent; border-top: none;
    border-left: none; border-right: none; box-shadow: none; }
stackswitcher > button:hover { color: #ffffff; }
stackswitcher > button:checked { color: #ff5a1f;
    border-bottom: 2px solid #ff5a1f; }
button { background: #2a2338; color: #e6e2f2; border: 1px solid #463a5c;
    border-radius: 8px; padding: 6px 12px; box-shadow: none; }
button:hover { background: #362c49; }
.dpi-card { background: #332a44; border-radius: 12px; padding: 14px 8px;
    border: 2px solid transparent; }
.dpi-card:checked { border-color: #3ddc84; background: #2f3a3a; }
.dpi-value { color: #ffffff; font-size: 18px; font-weight: 800; }
.dpi-name { color: #b7b0c8; font-size: 11px; }
entry, dropdown, spinbutton { background: #332a44; color: #e9e6f2;
    border-radius: 8px; border: 1px solid #463a5c; }
entry:focus, dropdown:focus, spinbutton:focus { border-color: #ff5a1f; }
dropdown > button, dropdown > button > box { background: #332a44;
    color: #e9e6f2; box-shadow: none; }
dropdown > button:hover { background: #3a2f4d; }
dropdown > button > label { color: #e9e6f2; }
dropdown > button label { background: transparent; color: #e9e6f2; }
dropdown > button:checked, dropdown > button:checked:hover,
dropdown > button:checked:backdrop { background: #3a2f4d; color: #e9e6f2;
    box-shadow: none; }
dropdown > button:checked label,
dropdown > button:checked:backdrop label { background: transparent;
    color: #e9e6f2; }
popover, popover.background { background: transparent; }
popover > contents { background: #2a2338; color: #e9e6f2;
    border: 1px solid #463a5c; border-radius: 10px; }
popover listview, popover list { background: #2a2338; color: #e9e6f2; }
popover listview > row, popover list > row { background: transparent;
    color: #e9e6f2; padding: 7px 10px; }
popover listview > row:hover, popover list > row:hover { background: #362c49; }
popover listview > row:selected, popover list > row:selected {
    background: #ff5a1f; color: #1b1526; }
popover listview > row:selected label, popover list > row:selected label {
    color: #1b1526; }
popover entry, popover entry > text { background: #332a44; color: #e9e6f2;
    border-radius: 6px; }
popover entry image { color: #a29cb3; }
switch:checked { background-color: #ff5a1f; }
scale > trough > highlight { background-color: #ff5a1f; }
scale > trough > slider { background-color: #ffffff; }
button.accent { background: #ff5a1f; color: #1b1526; font-weight: 700;
    border-radius: 8px; border: none; }
button.accent:hover { background: #ff7440; }
scrolledwindow { background: transparent; border: none; }
list, listbox { background: #241d31; border-radius: 10px; }
list > row, listbox > row { background: transparent; padding: 8px 12px; }
list > row:hover, listbox > row:hover { background: #2f2740; }
list > row:selected, listbox > row:selected { background: #3a2f4d; }
spinbutton > text { color: #e9e6f2; background: transparent; }
spinbutton > button { background: transparent; border: none; }
.notebook-tab { padding: 4px 10px; }
"""


def label(text, css=None, xalign=0.0):
    widget = Gtk.Label(label=text, xalign=xalign)
    if css:
        for name in css.split():
            widget.add_css_class(name)
    return widget


def card(title, subtitle=None):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.add_css_class("card")
    box.append(label(title, "card-title"))
    if subtitle:
        box.append(label(subtitle, "muted"))
    return box


class MacroDialog(Gtk.Window):
    def __init__(self, parent, macro, on_save):
        super().__init__(title="Macro")
        self.set_transient_for(parent)
        self.set_modal(True)
        self.set_default_size(440, 460)
        self.on_save = on_save

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        for side in ("top", "bottom", "start", "end"):
            getattr(box, f"set_margin_{side}")(12)
        self.set_child(box)

        box.append(label(
            "key a down / key a up / mouse left down / mouse right up\n"
            "wait 50 / name Foo / cycle 3   (modifiers: ctrl shift alt win)",
            "muted"))
        self.view = Gtk.TextView()
        self.view.set_monospace(True)
        self.view.get_buffer().set_text(
            ajazz.macro_to_script(macro) if macro else MACRO_TEMPLATE)
        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True)
        scroller.set_child(self.view)
        box.append(scroller)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions.set_halign(Gtk.Align.END)
        cancel = Gtk.Button(label="Cancel")
        cancel.connect("clicked", lambda *_: self.close())
        save = Gtk.Button(label="Save")
        save.add_css_class("accent")
        save.connect("clicked", self.save)
        actions.append(cancel)
        actions.append(save)
        box.append(actions)

    def save(self, *_):
        buf = self.view.get_buffer()
        text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
        try:
            macro = ajazz.parse_macro_script(text)
        except (ValueError, IndexError) as exc:
            self.set_title(f"Macro - {exc}")
            return
        self.on_save(macro)
        self.close()


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(
            application=app, title="AJAZZ AJ199 MAX Carbon Fiber Driver")
        self.set_default_size(1040, 720)
        self.macros = ajazz.load_macros(MACRO_FILE)
        self.cfg = None
        self.keys = None
        self.updating = False
        self._cfg_timer = 0
        self._key_timer = 0
        self._link_ok = None

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.set_child(root)
        root.append(self.build_sidebar())

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        main.set_hexpand(True)
        root.append(main)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        for side in ("top", "start", "end"):
            getattr(header, f"set_margin_{side}")(10)
        header.set_margin_bottom(4)
        main.append(header)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.add_titled(self.build_keys_page(), "keys", "Key remapping")
        self.stack.add_titled(self.build_dpi_page(), "dpi", "DPI")
        self.stack.add_titled(self.build_performance_page(), "perf",
                              "Performance")
        self.stack.add_titled(self.build_others_page(), "others", "Others")

        switcher = Gtk.StackSwitcher()
        switcher.set_stack(self.stack)
        switcher.set_valign(Gtk.Align.CENTER)
        header.append(switcher)
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        header.append(spacer)
        self.battery_chip = label("Battery -", "chip")
        self.link_chip = label("Link -", "chip")
        header.append(self.battery_chip)
        header.append(self.link_chip)

        self.stack.set_vexpand(True)
        main.append(self.stack)
        self.status = label("ready", "muted")
        self.status.set_margin_start(18)
        self.status.set_margin_bottom(8)
        main.append(self.status)

        GLib.idle_add(self.reload_all)
        self.battery_chip.set_tooltip_text(
            "Read directly from the mouse firmware (protocol A bytes 8/9). "
            "Steady red LED means charging; it is not a battery level.")
        GLib.timeout_add_seconds(3, self.poll)

    # ---- sidebar -----------------------------------------------------------

    def build_sidebar(self):
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        side.add_css_class("sidebar")
        side.set_size_request(236, -1)
        for name in ("top", "start", "end"):
            getattr(side, f"set_margin_{name}")(16)
        side.append(label("AJAZZ MOUSE", "app-kicker"))
        side.append(label("MAX", "app-title"))
        self.side_status = label("● onboard configuration", "sidebar-item")
        side.append(self.side_status)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        info.set_margin_top(6)
        self.side_fw = label("firmware -", "muted")
        self.side_ver = label("version -", "muted")
        info.append(self.side_fw)
        info.append(self.side_ver)
        side.append(info)

        space = Gtk.Box()
        space.set_vexpand(True)
        side.append(space)

        reset = Gtk.Button(label="Reset all defaults")
        reset.connect("clicked", lambda *_: self.reset_all())
        side.append(reset)
        side.append(label("Unofficial Linux tool · protocol A", "muted"))
        return side

    def set_status(self, text):
        self.status.set_text(text)

    def with_device(self, action, done=None):
        try:
            with ajazz.Device() as dev:
                result = action(dev)
        except (RuntimeError, ValueError, OSError, SystemExit) as exc:
            self.set_status(str(exc))
            return None
        if done:
            self.set_status(done)
        return result

    # ---- reload ------------------------------------------------------------

    def reload_all(self):
        self.refresh_info()
        self.refresh_config()
        self.refresh_keys()
        return False

    def poll(self):
        self.refresh_info(quiet=True)
        return True

    def refresh_info(self, quiet=False):
        def read(dev):
            level, charging = dev.battery()
            if charging:
                battery = "Charging"
            else:
                battery = "-" if level is None else f"{level}%"
            link = dev.connection()
            wired = dev.wired
            if wired:
                link_text = "Wired"
            elif link == 2:
                link_text = "2.4G online"
            elif link is not None:
                link_text = "asleep/offline"
            else:
                link_text = "unknown"
            return {
                "path": dev.path,
                "firmware": dev.firmware() or "unknown",
                "version": dev.version() or "unknown",
                "battery": battery,
                "battery_chip": ("Charging" if charging
                                 else f"Battery {battery}"),
                "link": link_text,
                "link_ok": wired or link == 2,
                "wired": wired,
            }

        values = self.with_device(read, None if quiet else "device synced")
        if not values:
            return
        was_online = self._link_ok
        self._link_ok = values["link_ok"]
        self._path = values["path"]
        self._firmware = values["firmware"]
        self._version = values["version"]
        self._battery = values["battery"]
        self.side_fw.set_text("firmware " + values["firmware"])
        self.side_ver.set_text("version " + values["version"])
        self.battery_chip.set_text(values["battery_chip"])
        self.link_chip.set_text(values["link"])
        self.side_status.set_text(
            "● wired" if values["wired"] else
            "● 2.4G" if values["link_ok"] else "● offline")
        if self.info_labels:
            self.info_labels["path"].set_text(values["path"])
            self.info_labels["firmware"].set_text(values["firmware"])
            self.info_labels["version"].set_text(values["version"])
            self.info_labels["battery"].set_text(values["battery"])
        if was_online is False and values["link_ok"]:
            self.refresh_config()
            self.refresh_keys()

    # ---- key remapping page ------------------------------------------------

    def build_keys_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        for side in ("top", "bottom", "start", "end"):
            getattr(page, f"set_margin_{side}")(18)

        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        hero.add_css_class("hero")
        hero.set_hexpand(True)
        hero.set_size_request(320, -1)
        image = Gtk.Picture.new_for_filename(os.path.join(HERE, "mouse.png"))
        image.set_content_fit(Gtk.ContentFit.CONTAIN)
        image.set_can_shrink(True)
        image.set_hexpand(True)
        image.set_vexpand(True)
        image.set_size_request(280, 420)
        for side in ("top", "bottom", "start", "end"):
            getattr(image, f"set_margin_{side}")(12)
        hero.append(image)
        page.append(hero)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        panel.set_size_request(380, -1)
        panel.append(label("Button mapping", "card-title"))
        panel.append(label(
            "Pick a function for each button. Changes apply automatically.",
            "muted"))
        grid = Gtk.Grid(row_spacing=8, column_spacing=8)
        self.key_dropdowns = {}
        self.key_values = {}
        for row, i in enumerate((1, 2, 3, 4)):
            grid.attach(label(BUTTON_NAMES[i]), 0, row, 1, 1)
            dropdown = Gtk.DropDown()
            dropdown.set_hexpand(True)
            dropdown.connect("notify::selected", self.on_key_selected, i)
            grid.attach(dropdown, 1, row, 1, 1)
            self.key_dropdowns[i] = dropdown
            self.key_values[i] = []
            self.fill_key_dropdown(i, DEFAULT_KEYS[i])
        panel.append(grid)

        reset = Gtk.Button(label="Reset to default")
        reset.set_halign(Gtk.Align.START)
        reset.connect("clicked", lambda *_: self.reset_keys())
        panel.append(reset)
        page.append(panel)
        return page

    def binding_options(self, raw):
        options = list(zip(PRESETS, PRESET_VALUES))
        seen = {value for _, value in options}
        for index, macro in enumerate(self.macros):
            value = f"macro:{index}"
            if value not in seen:
                options.append((f"Macro: {macro.get('name', 'macro')}", value))
                seen.add(value)
        current = ajazz.binding_name(raw)
        if current not in seen:
            options.insert(0, (f"Current: {current}", current))
        return options

    def fill_key_dropdown(self, index, raw):
        options = self.binding_options(raw)
        values = [value for _, value in options]
        dropdown = self.key_dropdowns[index]
        dropdown.set_model(Gtk.StringList.new([text for text, _ in options]))
        self.key_values[index] = values
        current = ajazz.binding_name(raw)
        dropdown.set_selected(values.index(current) if current in values else 0)

    def on_key_selected(self, _dropdown, _param, _index):
        if self.updating or self.keys is None:
            return
        self.schedule_keys()

    def refresh_key_options(self):
        if not self.keys:
            return
        self.updating = True
        for i in range(1, 5):
            self.fill_key_dropdown(i, self.keys[i])
        self.updating = False

    def schedule_keys(self):
        if self.updating or self.keys is None:
            return
        if self._key_timer:
            GLib.source_remove(self._key_timer)
        self._key_timer = GLib.timeout_add(500, self.commit_keys)

    def commit_keys(self):
        self._key_timer = 0
        keys = list(self.keys)
        try:
            for i in range(1, 5):
                selected = self.key_dropdowns[i].get_selected()
                values = self.key_values[i]
                if 0 <= selected < len(values):
                    keys[i] = ajazz.parse_binding(values[selected])
        except ValueError as exc:
            self.set_status(str(exc))
            return False

        def write(dev):
            dev.set_keys(keys)

        self.with_device(write, "buttons applied")
        self.keys = keys
        return False

    def refresh_keys(self):
        keys = self.with_device(lambda dev: dev.keys(), "buttons read")
        if not keys:
            return
        self.keys = keys
        self.updating = True
        for i in range(1, 5):
            self.fill_key_dropdown(i, keys[i])
        self.updating = False

    def reset_keys(self):
        if self.keys is None:
            return
        keys = list(DEFAULT_KEYS)
        self.updating = True
        for i in range(1, 5):
            self.fill_key_dropdown(i, keys[i])
        self.updating = False

        def write(dev):
            dev.set_keys(keys)

        self.with_device(write, "buttons reset")
        self.keys = keys

    # ---- DPI page ----------------------------------------------------------

    def build_dpi_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        for side in ("top", "bottom", "start", "end"):
            getattr(page, f"set_margin_{side}")(18)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        top.append(label("DPI profiles", "card-title"))
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        top.append(spacer)
        reset = Gtk.Button(label="Restore default settings")
        reset.connect("clicked", lambda *_: self.reset_config())
        top.append(reset)
        page.append(top)

        cards = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.dpi_buttons = []
        self.dpi_labels = []
        group = None
        for i in range(6):
            button = Gtk.ToggleButton()
            button.add_css_class("dpi-card")
            button.set_hexpand(True)
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            value = label("", "dpi-value", 0.5)
            name = label(f"Profile {i + 1}", "dpi-name", 0.5)
            inner.append(value)
            inner.append(name)
            button.set_child(inner)
            if group is None:
                group = button
            else:
                button.set_group(group)
            button.connect("toggled", self.on_dpi_card, i)
            cards.append(button)
            self.dpi_buttons.append(button)
            self.dpi_labels.append(value)
        page.append(cards)

        panel = card("Active profile")
        sel = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        sel.append(label("Slow", "muted"))
        self.dpi_scale = Gtk.Scale.new_with_range(
            Gtk.Orientation.HORIZONTAL, 50, 12000, 50)
        self.dpi_scale.set_draw_value(False)
        self.dpi_scale.set_hexpand(True)
        self.dpi_scale.set_size_request(180, -1)
        self.dpi_scale.connect("value-changed", self.on_dpi_scale)
        sel.append(self.dpi_scale)
        sel.append(label("Fast", "muted"))
        self.dpi_spin = Gtk.SpinButton.new_with_range(50, 12000, 50)
        self.dpi_spin.set_width_chars(6)
        self.dpi_spin.set_size_request(96, -1)
        self.dpi_spin.connect("value-changed", self.on_dpi_spin)
        sel.append(self.dpi_spin)
        panel.append(sel)
        page.append(panel)

        note = label("DPI controls sensitivity. The physical DPI button cycles "
                     "through the six profiles.", "muted")
        note.set_halign(Gtk.Align.CENTER)
        page.append(note)
        return page

    def set_dpi_controls(self, value):
        self.updating = True
        self.dpi_scale.set_value(value)
        self.dpi_spin.set_value(value)
        self.updating = False

    def on_dpi_card(self, button, index):
        if self.updating or not button.get_active() or not self.cfg:
            return
        self.cfg["dpi_index"] = index
        self.set_dpi_controls(self.cfg["dpi"][index])
        self.schedule_config()

    def on_dpi_scale(self, scale):
        if self.updating or not self.cfg:
            return
        value = int(round(scale.get_value() / 50) * 50)
        self.set_dpi_value(value)

    def on_dpi_spin(self, spin):
        if self.updating or not self.cfg:
            return
        self.set_dpi_value(int(spin.get_value()))

    def set_dpi_value(self, value):
        index = self.cfg["dpi_index"]
        self.cfg["dpi"][index] = value
        self.dpi_labels[index].set_text(str(value))
        self.updating = True
        self.dpi_scale.set_value(value)
        self.dpi_spin.set_value(value)
        self.updating = False
        self.schedule_config()

    # ---- performance page --------------------------------------------------

    def build_performance_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        for side in ("top", "bottom", "start", "end"):
            getattr(page, f"set_margin_{side}")(18)
        page.set_homogeneous(True)

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        for column in (left, right):
            column.set_hexpand(True)
            page.append(column)

        light = card("Light setting", "Change the light effect of the mouse")
        self.light = Gtk.DropDown.new_from_strings(
            [LIGHT_NAMES[name] for name in LIGHTS])
        self.light.connect("notify::selected", self.on_light)
        light.append(self.light)
        left.append(light)

        roller = card("Roller direction", "Swap wheel up and wheel down")
        radio = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        self.scroll_forward = Gtk.CheckButton(label="Forward")
        self.scroll_reverse = Gtk.CheckButton(label="Reverse")
        self.scroll_reverse.set_group(self.scroll_forward)
        self.scroll_forward.connect("toggled", self.on_scroll)
        self.scroll_reverse.connect("toggled", self.on_scroll)
        radio.append(self.scroll_forward)
        radio.append(self.scroll_reverse)
        roller.append(radio)
        left.append(roller)

        polling = card("Polling rate (Hz)",
                       "Higher rates reduce input lag")
        rates = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        self.rate_buttons = []
        group = None
        for i, rate in enumerate(RATES):
            check = Gtk.CheckButton(label=str(rate))
            if group is None:
                group = check
            else:
                check.set_group(group)
            check.connect("toggled", self.on_rate, i)
            rates.append(check)
            self.rate_buttons.append(check)
        polling.append(rates)
        left.append(polling)

        debounce = card("Key debounce (milliseconds)",
                        "Lower is faster; too low can double-click")
        self.debounce_label = label("3 milliseconds", "row-title")
        self.debounce = Gtk.Scale.new_with_range(
            Gtk.Orientation.HORIZONTAL, 0, 20, 1)
        self.debounce.set_draw_value(False)
        self.debounce.set_hexpand(True)
        self.debounce.set_size_request(180, -1)
        self.debounce.connect("value-changed", self.on_debounce)
        debounce.append(self.debounce)
        debounce.append(self.debounce_label)
        left.append(debounce)

        hibernate = card("Hibernate (minutes)",
                         "Idle time before the mouse sleeps")
        self.sleep_label = label("3 minutes", "row-title")
        self.sleep = Gtk.Scale.new_with_range(
            Gtk.Orientation.HORIZONTAL, 0, 60, 1)
        self.sleep.set_draw_value(False)
        self.sleep.set_hexpand(True)
        self.sleep.set_size_request(180, -1)
        self.sleep.connect("value-changed", self.on_sleep)
        self.never_sleep = Gtk.CheckButton(label="Never sleep")
        self.never_sleep.connect("toggled", self.on_never_sleep)
        hibernate.append(self.sleep)
        line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        line.append(self.sleep_label)
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        line.append(spacer)
        line.append(self.never_sleep)
        hibernate.append(line)
        left.append(hibernate)

        sensor = card("Sensor setting")
        self.sensor_switches = {}
        for title, detail, key in SENSORS:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            text.set_hexpand(True)
            text.append(label(title, "row-title"))
            sub = label(detail, "muted")
            sub.set_wrap(True)
            text.append(sub)
            switch = Gtk.Switch()
            switch.set_valign(Gtk.Align.CENTER)
            switch.connect("notify::active", self.on_sensor)
            row.append(text)
            row.append(switch)
            sensor.append(row)
            self.sensor_switches[key] = switch
        right.append(sensor)

        mode = card("Mode setting")
        esports = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        text.set_hexpand(True)
        text.append(label("eSports mode", "row-title"))
        sub = label("Most active sensor/report mode, more power use", "muted")
        sub.set_wrap(True)
        text.append(sub)
        self.esports = Gtk.Switch()
        self.esports.set_valign(Gtk.Align.CENTER)
        self.esports.connect("notify::active", self.on_esports)
        esports.append(text)
        esports.append(self.esports)
        mode.append(esports)
        right.append(mode)

        lod = card("LOD silent height",
                   "Distance at which the mouse stops tracking")
        lod_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        self.lod_1 = Gtk.CheckButton(label="1 mm")
        self.lod_2 = Gtk.CheckButton(label="2 mm")
        self.lod_2.set_group(self.lod_1)
        self.lod_1.connect("toggled", self.on_lod)
        self.lod_2.connect("toggled", self.on_lod)
        lod_row.append(self.lod_1)
        lod_row.append(self.lod_2)
        lod.append(lod_row)
        right.append(lod)
        return page

    def on_light(self, dropdown, _param):
        if self.updating or not self.cfg:
            return
        self.cfg["light_mode"] = dropdown.get_selected()
        self.schedule_config()

    def on_scroll(self, check, *_):
        if self.updating or not self.cfg or not check.get_active():
            return
        self.cfg["scroll_flag"] = 0 if self.scroll_forward.get_active() else 1
        self.schedule_config()

    def on_rate(self, check, index):
        if self.updating or not self.cfg or not check.get_active():
            return
        self.cfg["rate_index"] = index
        self.cfg["rate"] = RATES[index]
        self.schedule_config()

    def on_debounce(self, scale):
        if self.updating or not self.cfg:
            return
        value = int(scale.get_value())
        self.cfg["debounce"] = value
        self.debounce_label.set_text(f"{value} milliseconds")
        self.schedule_config()

    def on_sleep(self, scale):
        if self.updating or not self.cfg:
            return
        value = int(scale.get_value())
        self.cfg["sleep_minutes"] = value
        self.sleep_label.set_text("never" if value == 0 else f"{value} minutes")
        if self.never_sleep.get_active() != (value == 0):
            self.updating = True
            self.never_sleep.set_active(value == 0)
            self.sleep.set_sensitive(value != 0)
            self.updating = False
        self.schedule_config()

    def on_never_sleep(self, check, *_):
        if self.updating or not self.cfg:
            return
        if check.get_active():
            self.updating = True
            self.sleep.set_value(0)
            self.sleep.set_sensitive(False)
            self.updating = False
            self.cfg["sleep_minutes"] = 0
            self.sleep_label.set_text("never")
            self.schedule_config()
        else:
            self.updating = True
            self.sleep.set_sensitive(True)
            self.sleep.set_value(max(1, self.cfg["sleep_minutes"] or 3))
            self.updating = False
            self.cfg["sleep_minutes"] = int(self.sleep.get_value())
            self.sleep_label.set_text(f"{self.cfg['sleep_minutes']} minutes")
            self.schedule_config()

    def on_sensor(self, switch, _param):
        if self.updating or not self.cfg:
            return
        flags = 0
        for key, widget in self.sensor_switches.items():
            if widget.get_active():
                flags |= ajazz.SENSOR[key]
        self.cfg["sensor_flag"] = flags
        self.schedule_config()

    def on_esports(self, switch, _param):
        if self.updating or not self.cfg:
            return
        self.cfg["highspeed"] = 1 if switch.get_active() else 0
        self.schedule_config()

    def on_lod(self, check, *_):
        if self.updating or not self.cfg or not check.get_active():
            return
        self.cfg["lod"] = 1 if self.lod_1.get_active() else 2
        self.schedule_config()

    # ---- others page -------------------------------------------------------

    def build_others_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        for side in ("top", "bottom", "start", "end"):
            getattr(page, f"set_margin_{side}")(18)

        info = card("Device")
        self.info_labels = {}
        grid = Gtk.Grid(row_spacing=6, column_spacing=12)
        for row, key in enumerate(("path", "firmware", "version", "battery")):
            grid.attach(label(key, "muted"), 0, row, 1, 1)
            value = label("-", "row-title")
            grid.attach(value, 1, row, 1, 1)
            self.info_labels[key] = value
        info.append(grid)
        page.append(info)

        macro_card = card("Macros", "Stored in macros.json, uploaded on demand")
        self.macro_list = Gtk.ListBox()
        self.macro_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        scroller = Gtk.ScrolledWindow()
        scroller.set_min_content_height(180)
        scroller.set_vexpand(True)
        scroller.set_child(self.macro_list)
        macro_card.append(scroller)
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for text, handler in (
                ("Add", self.add_macro), ("Edit", self.edit_macro),
                ("Delete", self.delete_macro),
                ("Upload to mouse", self.upload_macros)):
            button = Gtk.Button(label=text)
            button.connect("clicked", lambda _b, h=handler: h())
            if text == "Upload to mouse":
                button.add_css_class("accent")
            buttons.append(button)
        macro_card.append(buttons)
        macro_card.append(label(
            "Bind a button to a macro with macro:INDEX in Key remapping.",
            "muted"))
        page.append(macro_card)
        self.reload_macros()
        return page

    def reload_macros(self):
        child = self.macro_list.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.macro_list.remove(child)
            child = nxt
        for index, macro in enumerate(self.macros):
            text = (f"{index}: {macro.get('name', 'macro')}  "
                    f"(cycle {macro.get('cycle', 1)}, "
                    f"{len(macro.get('actions', []))} actions)")
            self.macro_list.append(label(text))

    def selected_macro(self):
        row = self.macro_list.get_selected_row()
        return row.get_index() if row else None

    def save_macro(self, index, macro):
        if index is None:
            self.macros.append(macro)
        else:
            self.macros[index] = macro
        try:
            ajazz.save_macros(MACRO_FILE, self.macros)
        except OSError as exc:
            self.set_status(str(exc))
            return
        self.reload_macros()
        self.refresh_key_options()
        self.set_status("macro saved")

    def add_macro(self):
        MacroDialog(self, None,
                    lambda macro: self.save_macro(None, macro)).present()

    def edit_macro(self):
        index = self.selected_macro()
        if index is None:
            self.set_status("select a macro first")
            return
        MacroDialog(self, self.macros[index],
                    lambda macro: self.save_macro(index, macro)).present()

    def delete_macro(self):
        index = self.selected_macro()
        if index is None:
            self.set_status("select a macro first")
            return
        del self.macros[index]
        ajazz.save_macros(MACRO_FILE, self.macros)
        self.reload_macros()
        self.refresh_key_options()
        self.set_status("macro deleted")

    def upload_macros(self):
        if not self.macros:
            self.set_status("no macros to upload")
            return
        self.with_device(lambda dev: dev.set_macros(self.macros),
                         f"uploaded {len(self.macros)} macro(s)")

    # ---- config sync -------------------------------------------------------

    def refresh_config(self):
        cfg = self.with_device(lambda dev: dev.config(), "settings read")
        if cfg:
            self.fill_config(cfg)

    def fill_config(self, cfg):
        self.cfg = cfg
        self.updating = True
        self.light.set_selected(cfg["light_mode"])
        if cfg["scroll_flag"]:
            self.scroll_reverse.set_active(True)
        else:
            self.scroll_forward.set_active(True)
        self.rate_buttons[cfg["rate_index"]].set_active(True)
        self.debounce.set_value(cfg["debounce"])
        self.debounce_label.set_text(f"{cfg['debounce']} milliseconds")
        self.sleep.set_value(cfg["sleep_minutes"])
        self.sleep_label.set_text("never" if cfg["sleep_minutes"] == 0
                                  else f"{cfg['sleep_minutes']} minutes")
        self.never_sleep.set_active(cfg["sleep_minutes"] == 0)
        self.sleep.set_sensitive(cfg["sleep_minutes"] != 0)
        for key, switch in self.sensor_switches.items():
            switch.set_active(bool(cfg["sensor_flag"] & ajazz.SENSOR[key]))
        self.esports.set_active(bool(cfg["highspeed"] & 1))
        self.lod_1.set_active(cfg["lod"] == 1)
        self.lod_2.set_active(cfg["lod"] != 1)
        for i, value in enumerate(cfg["dpi"]):
            self.dpi_labels[i].set_text(str(value))
        self.dpi_buttons[cfg["dpi_index"]].set_active(True)
        self.set_dpi_controls(cfg["dpi"][cfg["dpi_index"]])
        self.updating = False
        for key, text in (("path", getattr(self, "_path", "-")),
                          ("firmware", getattr(self, "_firmware", "-")),
                          ("version", getattr(self, "_version", "-")),
                          ("battery", getattr(self, "_battery", "-"))):
            self.info_labels[key].set_text(text)

    def schedule_config(self):
        if self.updating or self.cfg is None:
            return
        if self._cfg_timer:
            GLib.source_remove(self._cfg_timer)
        self._cfg_timer = GLib.timeout_add(300, self.commit_config)

    def commit_config(self):
        self._cfg_timer = 0
        if self.cfg is None:
            return False
        cfg = dict(self.cfg)
        cfg["dpi"] = list(cfg["dpi"])

        def write(dev):
            dev.set_config(cfg)
            dev.set_light(cfg["light_mode"])

        self.with_device(write, "settings applied")
        return False

    def reset_config(self):
        if self.cfg is None:
            return
        cfg = dict(DEFAULT_CONFIG)
        cfg["dpi"] = list(DEFAULT_CONFIG["dpi"])
        self.fill_config(cfg)
        self.schedule_config()

    def reset_all(self):
        self.reset_config()
        self.reset_keys()
        self.set_status("defaults applied")


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.ajazz.aj199max")

    def do_activate(self):
        Window(self).present()


def main():
    App().run([sys.argv[0] or "ajazz-gui"])


if __name__ == "__main__":
    main()
