"""FlexiCharger through the power_supply files tuxedo-drivers adds."""

from .sensors import ROOT, read_int, read_text

# The driver rounds any other value to the closest of these.
START_VALUES = (40, 50, 60, 70, 80, 95)
END_VALUES = (60, 70, 80, 90, 100)
RECOMMENDED = (70, 80)
MODES = ("maximum", "recommended", "custom")


def _supply(root):
    for supply in sorted((root / "sys/class/power_supply").glob("BAT*")):
        if (supply / "charge_control_end_threshold").exists():
            return supply
    return None


def read(root=ROOT):
    supply = _supply(root)
    if supply is None:
        return None
    return {
        "type": read_text(supply / "charge_type"),
        "start": read_int(supply / "charge_control_start_threshold"),
        "end": read_int(supply / "charge_control_end_threshold"),
    }


def apply(mode, start=None, end=None, root=ROOT):
    """Set the charge mode. Needs root."""
    if mode not in MODES:
        raise ValueError(f"unknown charge mode: {mode}")
    supply = _supply(root)
    if supply is None:
        raise OSError("this firmware has no charge threshold files")
    if mode == "recommended":
        start, end = RECOMMENDED
    if mode != "maximum":
        if start not in START_VALUES or end not in END_VALUES or start >= end:
            raise ValueError(f"unsupported thresholds: start {start}, stop {end}")
        (supply / "charge_control_start_threshold").write_text(str(start))
        (supply / "charge_control_end_threshold").write_text(str(end))
    (supply / "charge_type").write_text("Standard" if mode == "maximum" else "Custom")
