"""The artwork the window uses, and where it lives on this machine.

The pictures are the vendor's. The repository keeps them in artwork/, and
install.sh copies them next to the app. scripts/extract_assets.py makes that
folder from a Windows Control Center.
"""

import os
from pathlib import Path

_SYSTEM = "cc40/image/style_1/system/"
_CHARGER = "cc40/image/style_1/flexicharger/"
_LED = "kbled/image/page_leddevice/"

FILES = frozenset(
    [f"cc40/image/main/{n}.png" for n in (
        "btn_system", "btn_led", "btn_flexicharger", "btn_user_guide", "btn_minimize",
        "btn_collapse", "btn_fullscreen", "btn_close", "btn_menu_selected")]
    + [f"{_SYSTEM}{n}.png" for n in (
        "bg_main_gauge", "bg_main_gauge_stripes", "bg_main_gauge_ring", "pointer_main_gauge",
        "pointer_temp", "ic_temperature", "ic_clock", "ic_fan", "btn_arrow_left",
        "btn_main_function_selected", "bg_mem_gauge", "pointer_mem_gauge_2", "bar_status_1018",
        "btn_winkey", "btn_swap", "btn_fn", "btn_touchpad", "btn_ccd", "btn_airplane",
        "btn_caps", "btn_num", "btn_scr", "ic_blue_light", "ic_brightness", "ic_volume",
        "handle_slider", "btn_enable", "btn_disable")]
    + [f"{_CHARGER}{n}.png" for n in (
        "ic_battery_fair", "ic_battery_poor", "ic_battery_ac_fair", "ic_battery_ac_poor",
        "ic_battery_health", "ic_charge_threshold")]
    + ["kbled/image/ic_keyboard_small_on.png"]
    + [f"kbled/image/style1/{n}.png" for n in (
        "bg_bar_color_15", "bar_slider_color_15", "bar_slider_long", "handle_slider",
        "ic_timer", "ic_brightness")]
    + [f"{_LED}per_key_effect/btn_per_key_effect_static_{s}.png" for s in ("normal", "selected")]
    + [f"{_LED}led_mode_effect/btn_led_effect_{n}_{s}.png" for n in (
        "breath", "cycle", "dance", "flash", "random", "tempo", "wave")
        for s in ("normal", "selected")]
)


def default_dir():
    if os.environ.get("ACC_ASSETS"):
        return Path(os.environ["ACC_ASSETS"])
    data = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(data) / "acer-control-center/assets"


def missing(folder):
    return sorted(name for name in FILES if not (Path(folder) / name).is_file())
