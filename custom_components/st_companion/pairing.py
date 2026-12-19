"""Redeem a one-time app code without exposing the long-lived key to the UI."""
import hmac
import os
from pathlib import Path
import re
import tempfile

from cryptography.fernet import Fernet, InvalidToken
from .protocol import HOST


def challenge(code):
    host, _, secret = code.strip().partition(".")
    if not HOST.fullmatch(host) or not re.fullmatch(r"[a-zA-Z0-9_-]{43}=", secret):
        raise ValueError
    cipher = Fernet(secret.encode())
    nonce = os.urandom(32)
    return host, cipher, nonce, cipher.encrypt(b"ST1?" + nonce)


def recover(cipher, nonce, response):
    try:
        payload = cipher.decrypt(response, ttl=30)
    except InvalidToken:
        raise ValueError from None
    if len(payload) != 68 or not hmac.compare_digest(payload[:36], b"ST1!" + nonce):
        raise ValueError
    return payload[36:]


def store_key(config_dir, key):
    path = Path(config_dir) / ".storage" / "st_companion.key"
    if path.is_symlink() or len(key) != 32:
        raise ValueError
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        tmp = Path(file.name)
        try:
            file.write(key)
            file.flush()
            os.fsync(file.fileno())
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
