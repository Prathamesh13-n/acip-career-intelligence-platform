import json
import os
from pathlib import Path

from flask import current_app

from ..models import timestamp


def masked_account(user):
    name = (user.name.split(maxsplit=1) or [""])[0]
    first_name = "".join(char for char in name if char.isalpha())
    length = 4 if len(first_name) >= 4 else 2
    return {
        "name_prefix": first_name[:length],
        "email_prefix": user.email.partition("@")[0][:3],
    }


def record_login(user, event_type="login"):
    event = {"event": event_type, "timestamp": timestamp(), **masked_account(user)}
    path = Path(current_app.config.get("ACIP_LOGIN_LOG") or
                Path(current_app.instance_path) / "login-events.jsonl")
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0)
        descriptor = os.open(path, flags, 0o600)
        with os.fdopen(descriptor, "ab", buffering=0) as stream:
            stream.write((json.dumps(event) + "\n").encode("utf-8"))
    except OSError:
        current_app.logger.warning("Could not write to the ACIP login log.")
