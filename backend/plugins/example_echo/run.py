"""Bundled sample plugin — returns the input payload unchanged."""


def run(payload: dict) -> dict:
    """Echo the incoming dict for integration tests and demos."""
    return {"echo": payload}
