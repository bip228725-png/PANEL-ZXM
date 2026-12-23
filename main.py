# -*- coding: utf-8 -*-
"""PANEL ZXM PREMIUM: safe SetEdit catalog and opt-in Android settings manager."""

import json
import os
import random
from datetime import datetime, timezone
from dataclasses import replace
from pathlib import Path

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from settings_manager import (
    SAFE_SETTINGS, load_sources, mark_duplicates, parse_text, plan_safe_batch,
    summarize, validate_value,
)

APP_NAME = "PANEL ZXM PREMIUM"
BLUE = (0.04, 0.52, 1, 1)
CYAN = (0.15, 0.82, 1, 1)
BG = (0.018, 0.035, 0.075, 1)
PANEL = (0.035, 0.075, 0.14, 0.97)
TEXT = {
    "English": {
        "save": "Save settings", "saved": "Settings saved", "device": "DEVICE",
        "settings": "SETTINGS", "theme": "Theme", "language": "Language",
        "dark": "Dark", "light": "Light", "reset": "Reset local preferences",
        "reset_done": "Local preferences reset", "catalog": "Imported text catalog",
        "import": "Import TXT", "restore": "Restore last change",
        "permission": "Request Shizuku permission", "refresh": "Check connection",
        "keep": "Keep screen on",
    },
    "فارسی": {
        "save": "ذخیره تنظیمات", "saved": "تنظیمات ذخیره شد", "device": "دستگاه",
        "settings": "تنظیمات", "theme": "پوسته", "language": "زبان",
        "dark": "تیره", "light": "روشن", "reset": "بازنشانی تنظیمات محلی",
        "reset_done": "تنظیمات محلی بازنشانی شد", "catalog": "فهرست فایل‌های متنی",
        "import": "افزودن فایل TXT", "restore": "بازگردانی آخرین تغییر",
        "permission": "درخواست مجوز Shizuku", "refresh": "بررسی اتصال",
        "keep": "روشن ماندن صفحه",
    },
}

SAFE_SETTING_ROWS = (
    ("peak_refresh_rate", "Peak display refresh rate", "Suggested: device maximum. FPS is limited by the display and app.",
     "بیشینه نرخ نوسازی نمایشگر", "پیشنهاد: حداکثر دستگاه؛ FPS به نمایشگر و برنامه وابسته است."),
    ("min_refresh_rate", "Minimum display refresh rate", "Suggested: 0 (let Android manage it).",
     "کمینه نرخ نوسازی نمایشگر", "پیشنهاد: ۰ (مدیریت به Android سپرده شود)."),
    ("pointer_speed", "Pointer speed", "External mouse only; does not change touchscreen or game sensitivity.",
     "سرعت نشانگر", "فقط برای ماوس خارجی؛ روی لمس یا حساسیت بازی اثر ندارد."),
)


def card_canvas(widget, color=PANEL, radius=dp(18), outline=(0.12, 0.40, 0.68, 0.42)):
    with widget.canvas.before:
        Color(*color)
        widget._background = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[radius])
        Color(*outline)
        widget._outline = Line(rounded_rectangle=(widget.x, widget.y, widget.width, widget.height, radius), width=1)

    def update(*_):
        widget._background.pos = widget.pos
        widget._background.size = widget.size
        widget._outline.rounded_rectangle = (widget.x, widget.y, widget.width, widget.height, radius)

    widget.bind(pos=update, size=update)


class ParticleField(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.items = []
        self.enabled = True
        self.bind(size=self.reset, pos=self.reset)
        Clock.schedule_once(self.reset, 0)
        Clock.schedule_interval(self.tick, 1 / 30)

    def reset(self, *_):
        self.items = [
            [random.random() * max(1, self.width), random.random() * max(1, self.height),
             random.uniform(dp(1.5), dp(3.5)), random.uniform(-12, 12), random.uniform(-18, 18)]
            for _ in range(34)
        ]
        self.draw()

    def tick(self, dt):
        if not self.enabled:
            return
        for item in self.items:
            item[0] = (item[0] + item[3] * dt) % max(1, self.width)
            item[1] = (item[1] + item[4] * dt) % max(1, self.height)
        self.draw()

    def draw(self):
        self.canvas.clear()
        with self.canvas:
            Color(0.04, 0.40, 0.95, 0.055)
            Ellipse(pos=(self.x - self.width * 0.4, self.y + self.height * 0.48),
                    size=(self.width * 1.1, self.width * 1.1))
            Color(0.03, 0.65, 1, 0.035)
            Ellipse(pos=(self.right - self.width * 0.7, self.y - self.width * 0.35),
                    size=(self.width * 0.85, self.width * 0.85))
            for x, y, radius, _, _ in self.items:
                Color(0.20, 0.72, 1, 0.32)
                Ellipse(pos=(self.x + x, self.y + y), size=(radius * 2, radius * 2))


class ZSwitch(ButtonBehavior, Widget):
    active = BooleanProperty(False)
    accent = ListProperty(BLUE)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (dp(48), dp(27))
        self.bind(pos=self.draw, size=self.draw, active=self.draw, accent=self.draw)
        self.draw()

    def on_press(self):
        self.active = not self.active

    def draw(self, *_):
        self.canvas.clear()
        with self.canvas:
            Color(*(self.accent if self.active else (0.20, 0.27, 0.37, 1)))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(15)])
            Color(1, 1, 1, 1)
            diameter = dp(21)
            center = self.right - dp(13.5) if self.active else self.x + dp(13.5)
            Ellipse(pos=(center - diameter / 2, self.center_y - diameter / 2),
                    size=(diameter, diameter))


class ZXMApp(App):
    def build(self):
        self.title = APP_NAME
        self.path = os.path.join(self.user_data_dir, "panel_zxm_settings.json")
        self.data = self.load()
        self.tab = "HOME"
        self.device, self.android_version, self.max_refresh_rate = self.device_info()
        self.shizuku_state = "not_android"
        self.current_values = {}
        self.current_read_ok = {}
        self.setting_inputs = {}
        self.batch_items = []
        self.batch_cancelled = False
        self.batch_succeeded = 0
        self.batch_failed = 0
        self.batch_skipped = 0
        self.catalog = self.load_catalog()
        Window.clearcolor = BG

        root = FloatLayout()
        self.particles = ParticleField()
        root.add_widget(self.particles)
        self.main = BoxLayout(orientation="vertical", padding=[dp(13), dp(9), dp(13), dp(8)], spacing=dp(8))
        root.add_widget(self.main)
        self.header()
        self.tabs()
        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(2), scroll_type=["bars", "content"])
        self.content = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10),
                                 padding=[0, dp(2), 0, dp(12)])
        self.content.bind(minimum_height=self.content.setter("height"))
        self.scroll.add_widget(self.content)
        self.main.add_widget(self.scroll)
        self.footer()
        self.render()
        if self.data["keep"]:
            self.keep_screen(True)
        try:
            from android import activity
            activity.bind(on_activity_result=self.on_activity_result)
        except Exception:
            pass
        Window.bind(on_keyboard=self.key)
        Clock.schedule_once(self.check_shizuku, 0.5)
        return root

    def defaults(self):
        return {
            "theme": "Dark", "language": "English", "animations": True,
            "keep": False,
            "values": {"peak_refresh_rate": "", "min_refresh_rate": "", "pointer_speed": ""},
            "history": [], "imports": [],
        }

    def load(self):
        data = self.defaults()
        if not os.path.exists(self.path):
            return data
        with open(self.path, encoding="utf-8") as source:
            loaded = json.load(source)
        if not isinstance(loaded, dict):
            raise ValueError("Saved preferences are not a JSON object.")
        if loaded.get("theme") in ("Dark", "Light"):
            data["theme"] = loaded["theme"]
        if loaded.get("language") in ("English", "فارسی"):
            data["language"] = loaded["language"]
        for key in ("animations", "keep"):
            if isinstance(loaded.get(key), bool):
                data[key] = loaded[key]
        if isinstance(loaded.get("values"), dict):
            data["values"].update({
                key: str(value) for key, value in loaded["values"].items()
                if key in data["values"]
            })
        if isinstance(loaded.get("history"), list):
            data["history"] = [
                row for row in loaded["history"]
                if isinstance(row, dict) and row.get("key") in SAFE_SETTINGS
                and row.get("status") in ("Pending", "Applied", "Failed", "Restored", "Skipped")
            ][-100:]
        if isinstance(loaded.get("imports"), list):
            data["imports"] = [
                row for row in loaded["imports"]
                if isinstance(row, dict) and isinstance(row.get("text"), str)
                and len(row["text"].encode("utf-8")) <= 512 * 1024
            ][-20:]
        return data

    def save(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        temporary = self.path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as destination:
            json.dump(self.data, destination, ensure_ascii=False, indent=2)
            destination.flush()
            os.fsync(destination.fileno())
        os.replace(temporary, self.path)

    def device_info(self):
        try:
            from jnius import autoclass
            build = autoclass("android.os.Build")
            version = autoclass("android.os.Build$VERSION")
            bridge = autoclass("org.zxm.panelzxm.ShizukuBridge")
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            maximum = float(bridge.maxRefreshRate(activity))
            return (f"{build.MANUFACTURER} {build.MODEL}".strip(),
                    f"Android {version.RELEASE} (API {version.SDK_INT})", maximum)
        except ImportError:
            return "Android device not detected", "Android version unavailable", 0.0

    def load_catalog(self):
        base = Path(__file__).resolve().parent / "assets" / "setedit_sources"
        records = load_sources(base) if base.is_dir() else []
        for index, imported in enumerate(self.data["imports"], start=1):
            records.extend(parse_text(imported["text"], imported.get("name", f"Imported {index}.txt")))
        records = mark_duplicates(records)
        if self.max_refresh_rate > 0:
            checked = []
            for record in records:
                if record.status == "Supported":
                    invalid = validate_value(record.key, record.value.strip('"'), self.max_refresh_rate)
                    if invalid:
                        record = replace(record, status="Unsupported", reason=invalid)
                checked.append(record)
            records = checked
        return records

    def text(self, key):
        return TEXT.get(self.data.get("language", "English"), TEXT["English"]).get(key, key)

    def ui(self, english, persian):
        return persian if self.data.get("language") == "فارسی" else english

    def header(self):
        header = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10))
        logo = Button(text="♛", font_size=sp(29), bold=True, color=(1, 1, 1, 1),
                      size_hint_x=None, width=dp(52), background_normal="", background_color=BLUE)
        header.add_widget(logo)
        titles = BoxLayout(orientation="vertical", spacing=0)
        titles.add_widget(Label(text="PANEL ZXM", bold=True, font_size=sp(19),
                                color=(0.92, 0.97, 1, 1), halign="left"))
        titles.add_widget(Label(text=self.ui("P R E M I U M  •  SAFE SETTINGS", "P R E M I U M  •  تنظیم امن"),
                                font_size=sp(8),
                                color=CYAN, halign="left"))
        header.add_widget(titles)
        self.status = Label(text="OFFLINE", bold=True, font_size=sp(8), color=CYAN,
                            size_hint_x=None, width=dp(70))
        header.add_widget(self.status)
        self.main.add_widget(header)

        device = BoxLayout(size_hint_y=None, height=dp(82), padding=dp(10), spacing=dp(10))
        card_canvas(device, color=(0.035, 0.10, 0.19, 0.98), outline=(0.05, 0.48, 0.85, 0.55))
        device.add_widget(Label(text="▣", font_size=sp(36), color=CYAN, size_hint_x=None, width=dp(54)))
        details = BoxLayout(orientation="vertical", spacing=dp(2))
        details.add_widget(Label(text=self.text("device").upper(), font_size=sp(8), bold=True,
                                 color=CYAN, halign="left"))
        details.add_widget(Label(text=self.device, font_size=sp(12), bold=True,
                                 color=(0.94, 0.97, 1, 1), halign="left", shorten=True))
        details.add_widget(Label(text=self.android_version, font_size=sp(8),
                                 color=(0.56, 0.68, 0.81, 1), halign="left"))
        device.add_widget(details)
        self.main.add_widget(device)

    def tabs(self):
        self.tabbar = BoxLayout(size_hint_y=None, height=dp(43), spacing=dp(5), padding=dp(3))
        card_canvas(self.tabbar, color=(0.025, 0.055, 0.10, 0.96), outline=(0.08, 0.22, 0.38, 0.7))
        self.buttons = {}
        for name in ("HOME", "MISC", "SETTINGS"):
            button = Button(text=name, bold=True, font_size=sp(10), background_normal="",
                            background_color=(0, 0, 0, 0), color=(0.62, 0.73, 0.85, 1))
            button.bind(on_release=lambda _, selected=name: self.choose(selected))
            self.tabbar.add_widget(button)
            self.buttons[name] = button
        self.main.add_widget(self.tabbar)

    def footer(self):
        footer = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8), padding=[dp(2), dp(3)])
        footer.add_widget(Label(
            text=self.ui("No game hooks • no hidden system changes",
                         "بدون دستکاری بازی • بدون تغییر پنهان سیستم"), font_size=sp(8),
            color=(0.57, 0.72, 0.86, 1), halign="left"
        ))
        save_button = Button(text=self.text("save"), bold=True, font_size=sp(10),
                             color=(1, 1, 1, 1), size_hint_x=None, width=dp(142),
                             background_normal="", background_color=BLUE)
        save_button.bind(on_release=self.save_toast)
        footer.add_widget(save_button)
        self.main.add_widget(footer)

    def choose(self, name):
        self.tab = name
        self.render()

    def render(self):
        for name, button in self.buttons.items():
            active = name == self.tab
            button.background_color = BLUE if active else (0, 0, 0, 0)
            button.color = (1, 1, 1, 1) if active else (0.62, 0.73, 0.85, 1)
        self.content.clear_widgets()
        if self.tab == "SETTINGS":
            self.settings_page()
        elif self.tab == "MISC":
            self.catalog_page()
        else:
            self.home_page()

    def heading(self, title, subtitle=""):
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(42), spacing=0)
        box.add_widget(Label(text=title, bold=True, font_size=sp(14),
                             color=(0.91, 0.96, 1, 1), halign="left"))
        if subtitle:
            box.add_widget(Label(text=subtitle, font_size=sp(8.5),
                                 color=(0.49, 0.66, 0.82, 1), halign="left"))
        self.content.add_widget(box)

    def hero(self, title, message, accent=CYAN):
        panel = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(100),
                          padding=[dp(14), dp(9)], spacing=dp(3))
        card_canvas(panel, color=(0.025, 0.13, 0.25, 0.98), outline=(0.05, 0.52, 0.95, 0.7))
        panel.add_widget(Label(text=title, font_size=sp(15), bold=True,
                               color=(0.96, 0.98, 1, 1), halign="left"))
        panel.add_widget(Label(text=message, font_size=sp(9), color=accent,
                               halign="left", valign="middle"))
        self.content.add_widget(panel)

    def home_page(self):
        self.hero(self.ui("PERSONAL PROFILE", "نمایه شخصی"),
                  self.ui("Your device and panel preferences in one place.",
                          "مشخصات دستگاه و ترجیحات پنل در یک‌جا."))
        self.heading(self.ui("PANEL PREFERENCES", "ترجیحات پنل"),
                     self.ui("These options apply to this app only.",
                             "این گزینه‌ها فقط روی خود برنامه اعمال می‌شوند."))
        self.info_card(
            self.ui("App preferences", "ترجیحات برنامه"),
            self.ui("Theme, language, and display options are saved on this device.",
                    "پوسته، زبان و گزینه‌های نمایش روی همین دستگاه ذخیره می‌شوند.")
        )
        self.info_card(
            self.ui("Device information", "مشخصات دستگاه"),
            f"{self.device} • {self.android_version}"
        )
        self.info_card(
            self.ui("Text catalog", "فهرست فایل‌ها"),
            self.ui("Review imported text files and supported Android settings in MISC.",
                    "فایل‌های متنی و تنظیمات پشتیبانی‌شده Android را در MISC ببینید.")
        )

    def catalog_page(self):
        counts = summarize(self.catalog)
        self.hero(self.ui("SETEDIT TEXT REVIEW", "بررسی متن‌های SetEdit"),
                  f"{len(self.catalog)} parsed lines • {counts['Supported']} allowlisted • "
                  f"{counts['Unsupported']} unsupported • {counts['Unsafe']} filtered")
        self.heading(self.ui("CATEGORIES", "دسته‌بندی"),
                     self.ui("Select a category to inspect source, value, and reason.",
                             "برای دیدن منبع، مقدار و دلیل، یک دسته را انتخاب کنید."))
        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for category in ("FPS", "Touch", "Sensitivity", "Performance", "System"):
            rows = [item for item in self.catalog if item.category == category]
            button = Button(
                text=f"{category}\\n{len(rows)} entries",
                size_hint_y=None, height=dp(66), background_normal="",
                background_color=(0.035, 0.075, 0.14, 0.97),
                color=(0.92, 0.96, 1, 1), font_size=sp(10),
            )
            button.bind(on_release=lambda _, name=category: self.show_category(name))
            grid.add_widget(button)
        self.content.add_widget(grid)
        self.button_row(self.text("import"), self.import_text, "Re-scan bundled sources", self.rescan)
        self.info_card(
            self.ui("Security policy", "سیاست امنیتی"),
            self.ui("Files are parsed as text only. Shell, Registry, thermal, CPU, game-memory, "
                    "and unknown commands are never executed.",
                    "فایل‌ها فقط به‌صورت متن پردازش می‌شوند؛ دستورهای Shell، رجیستری، "
                    "Thermal/CPU، حافظه بازی و فرمان‌های ناشناخته اجرا نمی‌شوند.")
        )

    def show_category(self, category):
        entries = [item for item in self.catalog if item.category == category]
        if not entries:
            self.notice("No entries in this category.")
            return
        view = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8))
        scroll = ScrollView()
        rows = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        rows.bind(minimum_height=rows.setter("height"))
        for record in entries[:120]:
            if record.status == "Unsafe":
                text = self.ui("Filtered entry • not available", "مورد پالایش‌شده • نمایش داده نمی‌شود")
                color = (0.68, 0.77, 0.87, 1)
            else:
                status = self.ui(record.status, "پشتیبانی‌شده" if record.status == "Supported" else "ناسازگار")
                text = f"[b]{status}[/b]  {record.key} = {record.value}\\n"
                text += f"{record.source}:{record.line} • {record.table} • {record.reason}"
                color = CYAN if record.status == "Supported" else (0.68, 0.77, 0.87, 1)
            label = Label(text=text, markup=record.status != "Unsafe",
                          size_hint_y=None, height=dp(65), font_size=sp(8),
                          color=color, halign="left", valign="middle")
            label.bind(size=lambda widget, size: setattr(widget, "text_size", (size[0], None)))
            rows.add_widget(label)
        scroll.add_widget(rows)
        view.add_widget(scroll)
        popup = Popup(title=f"{category} ({len(entries)} entries)", content=view,
                      size_hint=(0.94, 0.82), auto_dismiss=True)
        popup.open()

    def info_card(self, title, message):
        panel = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(76),
                          padding=[dp(11), dp(8)], spacing=dp(2))
        card_canvas(panel)
        panel.add_widget(Label(text=title, bold=True, font_size=sp(10),
                               color=(0.91, 0.96, 1, 1), halign="left"))
        panel.add_widget(Label(text=message, font_size=sp(8),
                               color=(0.58, 0.70, 0.83, 1),
                               halign="left", valign="middle"))
        self.content.add_widget(panel)

    def button_row(self, first_text, first_action, second_text, second_action):
        row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(7))
        for text, action in ((first_text, first_action), (second_text, second_action)):
            button = Button(text=text, font_size=sp(9), background_normal="",
                            background_color=BLUE, color=(1, 1, 1, 1))
            button.bind(on_release=action)
            row.add_widget(button)
        self.content.add_widget(row)

    def settings_page(self):
        self.heading("SHIZUKU", self.ui("Explicit user permission is required for every system write.",
                                        "برای هر تغییر سیستمی، مجوز صریح کاربر لازم است."))
        self.info_card(self.ui("Connection status", "وضعیت اتصال"), self.status_description())
        self.button_row(self.text("refresh"), self.check_shizuku,
                        self.text("permission"), self.request_permission)
        guide = Button(
            text=self.ui("Wireless Debugging setup guide (Android 11+)",
                         "راهنمای Wireless Debugging (Android 11+)"),
            size_hint_y=None, height=dp(40), font_size=sp(9),
            background_normal="", background_color=(0.035, 0.075, 0.14, 0.97),
            color=(0.89, 0.95, 1, 1),
        )
        guide.bind(on_release=lambda *_: self.show_message(
            self.ui("Wireless Debugging", "راهنمای Wireless Debugging"),
            self.ui("Install the official Shizuku app. In Developer options, enable Wireless debugging, "
                    "pair Shizuku using the pairing code, then start its service. On Android versions "
                    "below 11, Shizuku may require a computer/ADB. No root or permission bypass is used.",
                    "برنامه رسمی Shizuku را نصب کنید؛ در Developer options، Wireless debugging را روشن "
                    "و با کد pairing جفت‌سازی کنید، سپس سرویس را اجرا کنید. در Android پایین‌تر از ۱۱ "
                    "ممکن است رایانه و ADB لازم باشد. Root یا دورزدن مجوز استفاده نمی‌شود.")
        ))
        self.content.add_widget(guide)

        self.heading(self.ui("ALLOWLISTED ANDROID SETTINGS", "تنظیمات مجاز Android"),
                     self.ui("Changes require confirmation and read-back verification.",
                             "تغییرات نیازمند تأیید و بررسی مجدد مقدار هستند."))
        for key, title, suggestion, title_fa, suggestion_fa in SAFE_SETTING_ROWS:
            self.setting_row(key, self.ui(title, title_fa), self.ui(suggestion, suggestion_fa))
        self.batch_button = Button(
            text=self.batch_button_text(),
            size_hint_y=None, height=dp(42), font_size=sp(9),
            background_normal="", background_color=BLUE, color=(1, 1, 1, 1),
        )
        self.batch_button.bind(on_release=self.start_safe_batch)
        self.content.add_widget(self.batch_button)
        self.button_row(self.text("restore"), self.confirm_restore,
                        self.text("import"), self.import_text)
        self.heading(self.ui("LOCAL APP PREFERENCES", "تنظیمات محلی برنامه"))
        theme_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        theme_row.add_widget(Label(text=self.text("theme"), color=(0.9, 0.95, 1, 1), font_size=sp(9)))
        for theme in ("Dark", "Light"):
            button = Button(text=self.text(theme.lower()), font_size=sp(9),
                            background_normal="", background_color=BLUE if self.data["theme"] == theme else PANEL,
                            color=(1, 1, 1, 1))
            button.bind(on_release=lambda _, selected=theme: self.set_preference("theme", selected))
            theme_row.add_widget(button)
        self.content.add_widget(theme_row)
        language_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        language_row.add_widget(Label(text=self.text("language"), color=(0.9, 0.95, 1, 1), font_size=sp(9)))
        for language in ("English", "فارسی"):
            button = Button(text=language, font_size=sp(9), background_normal="",
                            background_color=BLUE if self.data["language"] == language else PANEL,
                            color=(1, 1, 1, 1))
            button.bind(on_release=lambda _, selected=language: self.set_preference("language", selected))
            language_row.add_widget(button)
        self.content.add_widget(language_row)
        self.local_switch("Background animation", "animations")
        self.local_switch(self.text("keep"), "keep")
        reset = Button(text=self.text("reset"), size_hint_y=None, height=dp(40),
                       background_normal="", background_color=(0.55, 0.10, 0.17, 1),
                       color=(1, 1, 1, 1))
        reset.bind(on_release=self.confirm_reset)
        self.content.add_widget(reset)
        self.render_catalog_summary()
        self.render_history_summary()

    def setting_row(self, key, title, suggestion):
        panel = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(100),
                          padding=[dp(9), dp(6)], spacing=dp(3))
        card_canvas(panel)
        line = BoxLayout(size_hint_y=None, height=dp(25), spacing=dp(5))
        line.add_widget(Label(text=title, bold=True, font_size=sp(9),
                              color=(0.91, 0.96, 1, 1), halign="left"))
        current = self.current_values.get(key, "Not read")
        if current is None:
            current = "Unset"
        line.add_widget(Label(text=f"Current: {current}", font_size=sp(8),
                              color=CYAN, halign="right"))
        panel.add_widget(line)
        panel.add_widget(Label(text=suggestion, font_size=sp(7.5),
                               color=(0.58, 0.70, 0.83, 1), halign="left"))
        controls = BoxLayout(size_hint_y=None, height=dp(31), spacing=dp(5))
        value = TextInput(
            text=self.data["values"].get(key, ""), multiline=False,
            input_filter="float" if key != "pointer_speed" else "int",
            hint_text="Value", font_size=sp(9), size_hint_x=0.36,
            background_color=(0.02, 0.04, 0.08, 1), foreground_color=(1, 1, 1, 1),
        )
        self.setting_inputs[key] = value
        controls.add_widget(value)
        apply_button = Button(text="Apply", font_size=sp(8), background_normal="",
                              background_color=BLUE, color=(1, 1, 1, 1))
        apply_button.bind(on_release=lambda *_: self.confirm_apply(key, value.text))
        controls.add_widget(apply_button)
        panel.add_widget(controls)
        self.content.add_widget(panel)

    def local_switch(self, label, key):
        row = BoxLayout(size_hint_y=None, height=dp(42), padding=dp(9))
        card_canvas(row)
        row.add_widget(Label(text=label, font_size=sp(9), color=(0.9, 0.95, 1, 1), halign="left"))
        switch = ZSwitch(active=bool(self.data.get(key)))
        switch.bind(active=lambda _, value: self.set_preference(key, value))
        row.add_widget(switch)
        self.content.add_widget(row)

    def status_description(self):
        messages = {
            "ready": ("Shizuku is running and this app has permission.",
                      "Shizuku فعال است و مجوز برنامه تأیید شده است."),
            "permission_denied": ("Service is running; permission has not been granted.",
                                  "سرویس فعال است، اما مجوز برنامه داده نشده است."),
            "service_stopped": ("Shizuku is installed, but its service is not running.",
                                "Shizuku نصب است، اما سرویس آن اجرا نیست."),
            "not_installed": ("Official Shizuku app was not detected.",
                              "برنامه رسمی Shizuku شناسایی نشد."),
            "not_android": ("Bridge is available only in the Android APK.",
                            "پل Shizuku فقط در APK اندروید در دسترس است."),
        }
        english, persian = messages.get(
            self.shizuku_state, ("Connection status unknown.", "وضعیت اتصال نامشخص است.")
        )
        return self.ui(english, persian)

    def bridge(self):
        from jnius import autoclass
        bridge = autoclass("org.zxm.panelzxm.ShizukuBridge")
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        return bridge, activity

    def check_shizuku(self, *_):
        try:
            bridge, activity = self.bridge()
            self.max_refresh_rate = float(bridge.maxRefreshRate(activity))
            self.shizuku_state = str(bridge.state(activity))
            if self.shizuku_state == "ready":
                self.current_values = {}
                self.current_read_ok = {}
                for key in SAFE_SETTINGS:
                    result = self.bridge_result(bridge.readSetting(key))
                    self.current_read_ok[key] = result.get("ok") is True
                    value = result.get("actual")
                    self.current_values[key] = None if value in (None, "null", "") else str(value)
            else:
                self.current_values = {}
                self.current_read_ok = {}
            self.status.text = "SHIZUKU READY" if self.shizuku_state == "ready" else "SHIZUKU OFF"
        except Exception as error:
            self.shizuku_state = "not_android"
            self.status.text = "OFFLINE"
            self.toast(f"Shizuku unavailable: {error}")
        if self.tab == "SETTINGS":
            self.render()

    @staticmethod
    def bridge_result(value):
        return json.loads(str(value))

    def request_permission(self, *_):
        if self.shizuku_state != "permission_denied":
            self.show_message("Shizuku", "Start the official Shizuku service first, then check the connection.")
            return
        try:
            bridge, _ = self.bridge()
            bridge.requestPermission()
            self.show_message("Permission request", "Approve the request in Shizuku, then tap Check connection.")
        except Exception as error:
            self.notice(f"Could not request permission: {error}")

    def confirm_apply(self, key, value):
        error = validate_value(key, value, self.max_refresh_rate)
        if error:
            self.notice(error)
            return
        if self.shizuku_state != "ready":
            if self.shizuku_state == "permission_denied":
                self.notice("Permission Denied: approve PANEL ZXM in Shizuku before applying settings.")
            else:
                self.notice("Unsupported: Shizuku service must be installed and running.")
            return
        if not self.current_read_ok.get(key, False):
            self.notice("Failed: could not read the previous value. No change was made.")
            return
        try:
            number = float(value)
            other_key = "min_refresh_rate" if key == "peak_refresh_rate" else (
                "peak_refresh_rate" if key == "min_refresh_rate" else None
            )
            other_value = self.current_values.get(other_key) if other_key else None
            if other_value not in (None, "null", ""):
                other_number = float(other_value)
                if key == "peak_refresh_rate" and other_number > number:
                    self.notice("Peak refresh rate cannot be lower than the current minimum.")
                    return
                if key == "min_refresh_rate" and number > other_number:
                    self.notice("Minimum refresh rate cannot exceed the current peak.")
                    return
        except ValueError:
            self.notice("Could not validate the current display setting.")
            return
        self.confirm(
            "Confirm system change",
            f"Change Android System setting {key} to {value}? The current value will be saved first.",
            lambda: self.apply_setting(key, value),
        )

    def start_safe_batch(self, *_):
        if self.batch_items:
            self.batch_cancelled = True
            self.batch_button.text = self.ui("Cancelling after current setting…",
                                             "پس از تنظیم فعلی لغو می‌شود…")
            return
        if self.shizuku_state != "ready":
            self.notice("Shizuku must be active and approved before applying settings.")
            return
        requested = {key: field.text for key, field in self.setting_inputs.items()}
        planned, skipped = plan_safe_batch(
            requested, self.current_values, self.current_read_ok, self.max_refresh_rate
        )
        unchanged = [
            f"{key}: already has the requested value"
            for key, value in planned if self.current_values.get(key) == value
        ]
        planned = [
            (key, value) for key, value in planned
            if self.current_values.get(key) != value
        ]
        skipped.extend(unchanged)
        if not planned:
            self.notice(
                "No supported settings are ready to apply. Check device read access and values."
                + (f" {len(skipped)} item(s) skipped." if skipped else "")
            )
            return
        detail = "\n".join(f"{key} = {value}" for key, value in planned)
        detail += f"\n\n{len(skipped)} unsupported, invalid, or unconfigured setting(s) will be skipped."
        self.confirm(
            "Confirm supported settings",
            detail,
            lambda: self.begin_safe_batch(planned, len(skipped)),
        )

    def begin_safe_batch(self, planned, skipped_count):
        self.batch_items = list(planned)
        self.batch_cancelled = False
        self.batch_succeeded = 0
        self.batch_failed = 0
        self.batch_skipped = skipped_count
        self.batch_button.text = self.batch_button_text()
        Clock.schedule_once(self.apply_next_batch_item, 0)

    def batch_button_text(self):
        if self.batch_items:
            return self.ui("Cancel remaining settings", "لغو تنظیمات باقی‌مانده")
        return self.ui("Apply configured supported settings",
                       "اعمال مقادیر مجاز واردشده در فرم")

    def apply_next_batch_item(self, _dt):
        if self.batch_cancelled or not self.batch_items:
            self.finish_safe_batch()
            return
        key, value = self.batch_items.pop(0)
        entry = {
            "key": key, "old": None, "old_known": False, "new": value,
            "device": self.device, "device_status": self.shizuku_state,
            "time": datetime.now(timezone.utc).isoformat(), "status": "Pending",
            "detail": "Reading previous value before any change.",
        }
        self.data["values"][key] = value
        self.data["history"].append(entry)
        self.data["history"] = self.data["history"][-100:]
        self.save()
        try:
            bridge, _ = self.bridge()
            if str(bridge.state(self.activity_context())) != "ready":
                raise PermissionError("Shizuku service or permission is no longer available.")
            previous = self.bridge_result(bridge.readSetting(key))
            if previous.get("ok") is not True:
                raise RuntimeError(previous.get("stderr") or "Could not read the previous value.")
            old = previous.get("actual")
            old = None if old in (None, "null", "") else str(old)
            entry["old"] = old
            entry["old_known"] = True
            entry["detail"] = "Previous value saved; awaiting Android read-back."
            self.save()
            if old == value:
                entry["status"] = "Skipped"
                entry["detail"] = "Setting already has the requested value."
                self.batch_skipped += 1
            else:
                result = self.bridge_result(bridge.writeSetting(key, value))
                verified = result.get("ok") is True and str(result.get("actual")) == value
                entry["status"] = "Applied" if verified else "Failed"
                entry["detail"] = "System read-back matched." if verified else (
                    result.get("stderr") or "System read-back did not match."
                )
                if verified:
                    self.current_values[key] = value
                    self.batch_succeeded += 1
                else:
                    self.batch_failed += 1
            self.save()
        except Exception as error:
            entry["status"] = "Failed"
            entry["detail"] = str(error)
            self.save()
            self.batch_failed += 1
        Clock.schedule_once(self.apply_next_batch_item, 0)

    def activity_context(self):
        from jnius import autoclass
        return autoclass("org.kivy.android.PythonActivity").mActivity

    def finish_safe_batch(self):
        self.batch_items = []
        self.batch_cancelled = False
        if hasattr(self, "batch_button"):
            self.batch_button.text = self.batch_button_text()
        self.render()
        self.notice(
            f"Batch finished: {self.batch_succeeded} applied, {self.batch_failed} failed, "
            f"{self.batch_skipped} skipped."
        )

    def apply_setting(self, key, value):
        self.data["values"][key] = str(value)
        entry = {
            "key": key, "old": None, "old_known": False, "new": str(value),
            "device": self.device, "device_status": self.shizuku_state,
            "time": datetime.now(timezone.utc).isoformat(), "status": "Pending",
            "detail": "Reading previous value before any change.",
        }
        self.data["history"].append(entry)
        self.data["history"] = self.data["history"][-100:]
        self.save()
        try:
            bridge, _ = self.bridge()
            previous = self.bridge_result(bridge.readSetting(key))
            if previous.get("ok") is not True:
                entry["status"] = "Failed"
                entry["detail"] = previous.get("stderr") or "Could not read the previous value; no change was made."
                self.save()
                self.notice("Failed: could not read the previous value. No change was made.")
                return
            old = previous.get("actual")
            if old in (None, "null", ""):
                old = None
            else:
                old = str(old)
            entry["old"] = old
            entry["old_known"] = True
            entry["detail"] = "Previous value saved; awaiting Android read-back."
            self.save()
            result = self.bridge_result(bridge.writeSetting(key, str(value)))
            verified = result.get("ok") is True and str(result.get("actual")) == str(value)
            entry["status"] = "Applied" if verified else "Failed"
            entry["detail"] = "System read-back matched." if verified else result.get("stderr") or "System read-back did not match."
            if verified:
                self.current_values[key] = str(value)
            self.save()
            self.notice(entry["status"] + ": " + entry["detail"])
        except Exception as error:
            entry["status"] = "Failed"
            entry["detail"] = str(error)
            self.save()
            self.notice("Failed: " + entry["detail"])
        self.render()

    def confirm_restore(self, *_):
        candidate = next((
            item for item in reversed(self.data["history"])
            if item.get("status") in ("Applied", "Pending", "Failed")
            and item.get("old_known") is True and item.get("key") in SAFE_SETTINGS
        ), None)
        if not candidate:
            self.notice("There is no verified change to restore.")
            return
        self.confirm(
            "Restore previous value",
            f"Restore {candidate['key']} to {candidate.get('old') if candidate.get('old') is not None else 'unset'}?",
            lambda: self.restore_setting(candidate),
        )

    def restore_setting(self, entry):
        if self.shizuku_state != "ready":
            self.notice("Restore unavailable: Shizuku permission is not active.")
            return
        try:
            bridge, _ = self.bridge()
            if entry.get("old") is None:
                result = self.bridge_result(bridge.deleteSetting(entry["key"]))
            else:
                result = self.bridge_result(bridge.writeSetting(entry["key"], str(entry["old"])))
            restored = result.get("ok") is True
            entry["status"] = "Restored" if restored else "Failed"
            entry["detail"] = "Previous value verified." if restored else result.get("stderr", "Restore verification failed.")
            if restored:
                self.current_values[entry["key"]] = entry.get("old")
            self.save()
            self.notice(entry["status"] + ": " + entry["detail"])
        except Exception as error:
            entry["status"] = "Failed"
            entry["detail"] = str(error)
            self.save()
            self.notice("Restore failed: " + entry["detail"])
        self.render()

    def import_text(self, *_):
        try:
            from jnius import autoclass
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            intent = autoclass("android.content.Intent")
            action_open = intent.ACTION_OPEN_DOCUMENT
            picker = autoclass("android.content.Intent")(action_open)
            picker.addCategory(intent.CATEGORY_OPENABLE)
            picker.setType("text/plain")
            activity.startActivityForResult(picker, 2288)
        except Exception as error:
            self.notice(f"TXT picker unavailable: {error}")

    def on_activity_result(self, request_code, result_code, data):
        if request_code != 2288 or data is None:
            return
        try:
            from jnius import autoclass
            result_ok = autoclass("android.app.Activity").RESULT_OK
            if result_code != result_ok:
                return
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            uri = data.getData()
            if uri is None:
                self.notice("Import failed: no text file was selected.")
                return
            stream = activity.getContentResolver().openInputStream(uri)
            if stream is None:
                self.notice("Import failed: selected file could not be opened.")
                return
            BufferedReader = autoclass("java.io.BufferedReader")
            InputStreamReader = autoclass("java.io.InputStreamReader")
            reader = BufferedReader(InputStreamReader(stream, "UTF-8"))
            lines = []
            total_bytes = 0
            while True:
                line = reader.readLine()
                if line is None:
                    break
                text_line = str(line)
                total_bytes += len(text_line.encode("utf-8")) + 1
                if total_bytes > 512 * 1024:
                    reader.close()
                    self.notice("Import failed: text file is larger than 512 KiB.")
                    return
                lines.append(text_line)
            reader.close()
            text = "\n".join(lines)
            number = len(self.data["imports"]) + 1
            self.data["imports"].append({"name": f"Imported {number}.txt", "text": text})
            self.data["imports"] = self.data["imports"][-20:]
            self.save()
            self.catalog = self.load_catalog()
            self.render()
            self.notice("TXT imported and classified. No commands were executed.")
        except Exception as error:
            self.notice(f"Import failed: {error}")

    def rescan(self, *_):
        self.catalog = self.load_catalog()
        counts = summarize(self.catalog)
        self.notice(f"Scanned {len(self.catalog)} lines: {counts['Supported']} supported, "
                    f"{counts['Unsupported']} unsupported, {counts['Unsafe']} filtered.")

    def render_catalog_summary(self):
        counts = summarize(self.catalog)
        self.heading(self.text("catalog"), f"{len(self.catalog)} rows • "
                     f"{counts['Supported']} supported • {counts['Unsupported']} unsupported • "
                     f"{counts['Unsafe']} filtered")

    def render_history_summary(self):
        self.heading("OPERATION REPORT", "Applied is shown only after a successful read-back.")
        recent = self.data["history"][-5:]
        if not recent:
            self.info_card("No system changes", "No settings have been applied.")
            return
        for entry in reversed(recent):
            previous = "Unset" if entry.get("old") is None else entry.get("old")
            self.info_card(
                f"{entry.get('status', 'Unknown')} • {entry.get('key', '?')}",
                f"{previous} → {entry.get('new')} • {entry.get('device', '?')} • "
                f"{entry.get('device_status', '?')} • {entry.get('detail', '')}"
            )

    def set_preference(self, key, value):
        self.data[key] = value
        if key == "animations":
            self.particles.enabled = bool(value)
        if key == "keep":
            self.keep_screen(bool(value))
        if key == "theme":
            global BG
            BG = (0.91, 0.95, 0.99, 1) if value == "Light" else (0.018, 0.035, 0.075, 1)
            Window.clearcolor = BG
        self.save()
        self.render()

    def keep_screen(self, enabled):
        try:
            from jnius import autoclass
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            flags = autoclass("android.view.WindowManager$LayoutParams")
            window = activity.getWindow()
            if enabled:
                window.addFlags(flags.FLAG_KEEP_SCREEN_ON)
            else:
                window.clearFlags(flags.FLAG_KEEP_SCREEN_ON)
        except ImportError:
            return

    def confirm_reset(self, *_):
        self.confirm("Reset local preferences", "This does not undo Android system changes.",
                     self.reset_preferences)

    def reset_preferences(self):
        self.data = self.defaults()
        self.save()
        self.render()
        self.toast(self.text("reset_done"))

    def save_toast(self, *_):
        self.save()
        self.toast(self.text("saved"))

    def confirm(self, title, message, action):
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        layout.add_widget(Label(text=message, color=(0.92, 0.96, 1, 1), font_size=sp(10)))
        buttons = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        popup = Popup(title=title, content=layout, size_hint=(0.9, 0.36), auto_dismiss=False)
        cancel = Button(text="Cancel", background_normal="", background_color=(0.28, 0.34, 0.42, 1))
        accept = Button(text="Confirm", background_normal="", background_color=BLUE)
        cancel.bind(on_release=popup.dismiss)

        def accepted(*_):
            popup.dismiss()
            action()

        accept.bind(on_release=accepted)
        buttons.add_widget(cancel)
        buttons.add_widget(accept)
        layout.add_widget(buttons)
        popup.open()

    def show_message(self, title, message):
        label = Label(text=message, color=(0.92, 0.96, 1, 1), font_size=sp(10))
        Popup(title=title, content=label, size_hint=(0.9, 0.38)).open()

    def notice(self, message):
        self.show_message("PANEL ZXM", message)

    def toast(self, message):
        label = Label(text=message, size_hint=(None, None), size=(dp(245), dp(38)),
                      pos_hint={"center_x": 0.5, "y": 0.11}, bold=True,
                      color=(1, 1, 1, 1), font_size=sp(10))
        card_canvas(label, color=(0.04, 0.18, 0.31, 0.98))
        self.root.add_widget(label)
        Animation(opacity=0, duration=1.5).start(label)
        Clock.schedule_once(lambda _: self.root.remove_widget(label) if label.parent else None, 1.8)

    def key(self, _window, key, *_):
        if key == 27 and self.tab != "HOME":
            self.choose("HOME")
            return True
        return False

    def on_pause(self):
        self.save()
        return True

    def on_stop(self):
        self.save()


if __name__ == "__main__":
    ZXMApp().run()
