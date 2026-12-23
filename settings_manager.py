"""Safe parsing and classification for user-supplied SetEdit text files."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Iterable


SAFE_SETTINGS = {
    "peak_refresh_rate": ("FPS", "30..device maximum (Hz)"),
    "min_refresh_rate": ("FPS", "0..device maximum (Hz)"),
    "pointer_speed": ("Touch", "-7..7 (external mouse only)"),
}

_SETTING_LINE = re.compile(r'^\s*"?([A-Za-z0-9_.$:{}:/-]+)"?\s*=\s*(.*?)\s*$')
_WINDOWS_MARKERS = (
    "hkey_", "registry", "smoothmouse", "mousehover", "mouse", "doubleclick",
    "activewindowtracking", "extendedsounds", "tcp", "defaultttl", "sackopts",
)
_GAME_MARKERS = (
    "aimbot", "aim_bot", "headshot", "head_kill", "no_recoil", "nospread",
    "memorypatch", "libil2cpp", "esp_", "full_god_mode", "fixrecoil",
    "crosshairaccuracy", "joystickstability",
)
_DANGEROUS_MARKERS = (
    "thermal", "overclock", "throttl", "force_clk", "force_bus", "force_rail",
    "force_no_nap", "cpu.budget", "cpu.nooc", "devfreq/", "powerlevel",
)
_COMMAND_MARKERS = ("echo ", "/sys/", "memorypatch(", "sprintf_s(", "<objek", "<android/>", "<config")


@dataclass(frozen=True)
class SettingRecord:
    source: str
    line: int
    table: str
    key: str
    value: str
    category: str
    status: str
    reason: str
    duplicate_count: int = 1

    def as_dict(self):
        return asdict(self)


def normalize_key(key: str) -> str:
    key = key.strip().strip('"').strip()
    if key.casefold().startswith("settings.system."):
        key = key[len("Settings.System."):]
    return key.casefold()


def category_for(key: str) -> str:
    normalized = key.casefold()
    if any(token in normalized for token in ("fps", "frame", "refresh_rate", "refresh.rate")):
        return "FPS"
    if "sensitivity" in normalized or "sensivity" in normalized:
        return "Sensitivity"
    if any(token in normalized for token in ("touch", "pointer", "sensitivity", "sensivity", "dpi", "mouse")):
        return "Touch"
    if any(token in normalized for token in ("performance", "hwui", "dalvik", "ram", "lmk", "cpu", "gpu", "devfreq")):
        return "Performance"
    return "System"


def classify(table: str, key: str, value: str) -> tuple[str, str]:
    normalized = normalize_key(key)
    sample = f"{key} {value}".casefold()
    if not value.strip():
        return "Unsupported", "Empty value; there is nothing valid to apply."
    if any(marker in sample for marker in _GAME_MARKERS):
        return "Unsafe", "Game manipulation/cheat claim; never executed by this app."
    if any(marker in sample for marker in _COMMAND_MARKERS):
        return "Unsafe", "Executable shell, sysfs, or game-script syntax; never executed."
    if any(marker in sample for marker in _DANGEROUS_MARKERS):
        return "Unsafe", "Thermal, CPU, or low-level hardware control is excluded."
    if any(marker in sample for marker in _WINDOWS_MARKERS):
        return "Unsupported", "Windows Registry, mouse-driver, or TCP tuning syntax."
    if normalized in SAFE_SETTINGS and table == "System":
        return "Supported", SAFE_SETTINGS[normalized][1]
    if normalized in SAFE_SETTINGS and table != "Unknown":
        return "Unsupported", "This setting is only allowlisted in the Android System table."
    if normalized.startswith(("ro.", "persist.", "sys.", "debug.")):
        return "Unsupported", "Android system property; Settings Provider cannot change it."
    return "Unsupported", "Unknown or device-specific key; not in the strict allowlist."


def parse_text(text: str, source: str) -> list[SettingRecord]:
    table = "Unknown"
    parsed: list[tuple[int, str, str, str]] = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        lowered = line.casefold()
        if "system table" in lowered or "#system table" in lowered:
            table = "System"
        elif "global table" in lowered or "#global table" in lowered:
            table = "Global"
        elif "secure table" in lowered or "#secure table" in lowered:
            table = "Secure"
        match = _SETTING_LINE.match(raw_line)
        if not match:
            if any(marker in lowered for marker in _COMMAND_MARKERS):
                parsed.append((line_number, table, f"[raw command {line_number}]", line))
            continue
        key, value = match.groups()
        if not key:
            continue
        if key.casefold().startswith("settings.system."):
            table = "System"
        parsed.append((line_number, table, key.strip(), value.strip()))

    counts: dict[tuple[str, str], int] = {}
    for _, current_table, key, _ in parsed:
        identity = (current_table.casefold(), normalize_key(key))
        counts[identity] = counts.get(identity, 0) + 1

    records = []
    for line_number, current_table, key, value in parsed:
        status, reason = classify(current_table, key, value)
        identity = (current_table.casefold(), normalize_key(key))
        records.append(SettingRecord(
            source=source,
            line=line_number,
            table=current_table,
            key=key,
            value=value,
            category=category_for(key),
            status=status,
            reason=reason,
            duplicate_count=counts[identity],
        ))
    return records


def mark_duplicates(records: list[SettingRecord]) -> list[SettingRecord]:
    counts: dict[tuple[str, str], int] = {}
    for record in records:
        identity = (record.table.casefold(), normalize_key(record.key))
        counts[identity] = counts.get(identity, 0) + 1
    marked = []
    for record in records:
        identity = (record.table.casefold(), normalize_key(record.key))
        count = counts[identity]
        reason = re.sub(r" Duplicate in supplied files \(\d+ occurrences\)\.", "", record.reason)
        if count > 1:
            reason += f" Duplicate in supplied files ({count} occurrences)."
        marked.append(replace(record, duplicate_count=count, reason=reason))
    return marked


def load_sources(directory: Path) -> list[SettingRecord]:
    records = []
    for path in sorted(directory.glob("*.txt")):
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        records.extend(parse_text(text, path.name))
    return mark_duplicates(records)


def summarize(records: Iterable[SettingRecord]) -> dict[str, int]:
    result = {"Supported": 0, "Unsupported": 0, "Unsafe": 0}
    for record in records:
        result[record.status] = result.get(record.status, 0) + 1
    return result


def validate_value(key: str, value: str, max_refresh_rate: float) -> str | None:
    normalized = normalize_key(key)
    if normalized not in SAFE_SETTINGS:
        return "Key is not allowlisted."
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "Value must be numeric."
    if normalized == "pointer_speed":
        if not re.fullmatch(r"[+-]?\d+", str(value).strip()) or not -7 <= number <= 7:
            return "Pointer speed must be an integer from -7 to 7."
    elif normalized in ("min_refresh_rate", "peak_refresh_rate"):
        maximum = min(max_refresh_rate, 240)
        minimum = 0 if normalized == "min_refresh_rate" else 30
        if not minimum <= number <= maximum:
            return f"Refresh rate must be between {minimum:g} and {maximum:g} Hz."
    return None


def plan_safe_batch(values: dict, current_values: dict, read_ok: dict,
                    max_refresh_rate: float) -> tuple[list[tuple[str, str]], list[str]]:
    """Select configured, validated settings whose previous values were read."""
    candidates = []
    skipped = []
    for key in SAFE_SETTINGS:
        value = str(values.get(key, "")).strip()
        if not value:
            skipped.append(f"{key}: no value configured")
            continue
        error = validate_value(key, value, max_refresh_rate)
        if error:
            skipped.append(f"{key}: {error}")
            continue
        if not read_ok.get(key, False):
            skipped.append(f"{key}: previous value could not be read")
            continue
        candidates.append((key, value))

    desired = dict(candidates)
    min_value = desired.get("min_refresh_rate", current_values.get("min_refresh_rate"))
    peak_value = desired.get("peak_refresh_rate", current_values.get("peak_refresh_rate"))
    try:
        conflict = min_value not in (None, "", "null") and peak_value not in (None, "", "null") \
            and float(min_value) > float(peak_value)
    except (TypeError, ValueError):
        conflict = True
    if conflict:
        rejected = {"min_refresh_rate", "peak_refresh_rate"} & set(desired)
        candidates = [(key, value) for key, value in candidates if key not in rejected]
        skipped.extend(f"{key}: requested minimum is higher than requested peak"
                       for key in sorted(rejected))
    return candidates, skipped
