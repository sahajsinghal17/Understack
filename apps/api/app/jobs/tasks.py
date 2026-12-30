def infrastructure_smoke() -> dict[str, str]:
    """Return a fixed result from actual worker execution; no imported code."""
    return {"status": "ok", "task": "infrastructure_smoke"}
