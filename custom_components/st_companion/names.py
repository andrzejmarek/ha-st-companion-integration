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
