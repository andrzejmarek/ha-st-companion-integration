"""Keep diagnostics visible when Samsung sign-in is required."""


def account_ready(data):
    return data.get("status") not in {"authorization", "login", "signed_out"} and not data.get("sign_in_required", False)
