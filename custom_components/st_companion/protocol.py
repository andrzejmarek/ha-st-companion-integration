"""Validate the app's signed discovery record before any HTTP request."""
import hmac
import json
import re
from pathlib import Path

PROTOCOL = 1
HOST = re.compile(r"(?:local|[0-9a-f]{8})-st-companion")


def validated_host(data, key):
    if type(data.get("protocol")) is not int or data["protocol"] != PROTOCOL:
        raise ValueError("Incompatible app protocol")
    host = data.get("hostname", "")
    if not isinstance(host, str) or not HOST.fullmatch(host) or len(key) != 32:
        raise ValueError("Invalid app identity")
    fields = {k:v for k,v in data.items() if k != "signature"}
    raw = json.dumps(fields, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if not hmac.compare_digest(hmac.digest(key, raw, "sha256").hex(), data.get("signature", "")):
        raise ValueError("Invalid app signature")
    return host


def load_key(config_dir):
    path = Path(config_dir) / ".storage" / "st_companion.key"
    if path.is_symlink() or not path.is_file() or path.stat().st_size != 32:
        raise ValueError("Missing or invalid app key")
    return path.read_bytes()
