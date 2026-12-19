"""Display names only. Registry IDs and user overrides remain stable."""
import re


def device_name(name, language="pl"):
    if language != "pl":
        return name
    for prefix, value in (("Light Sensor - ", "Czujnik światła"),
                          ("Sound Sensor - ", "Czujnik dźwięku"),
                          ("Hub - ", "Hub")):
        if name.startswith(prefix):
            return f"{value} {name[len(prefix):]}"
    return name


def attribute_name(path, language="pl"):
    part, _, field = path.partition(".")
    cap, _, attr = field.rpartition(".")
    def words(value):
        return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", value.replace("_", " ")).strip().capitalize()
    label = words(attr or field or part)
    if cap and cap.rsplit(".", 1)[-1] != attr:
        label += f" ({words(cap.rsplit('.', 1)[-1])})"
    if part == "main":
        return label
    return (("Druga komora" if language=="pl" else "Second cavity") if part == "cavity-01" else part) + " – " + label


def reading_key(profile, part, key):
    """Choose wording by profile, independently of the registry's unique ID."""
    if part == "cavity-01":
        return "second_" + key
    if profile in ("washer", "dryer") and key in ("program", "phase"):
        return f"{profile}_{key}"
    if (profile, key) in {("light", "mode"), ("audio", "mode"), ("audio", "power")}:
        return f"{profile}_{key}"
    return key
