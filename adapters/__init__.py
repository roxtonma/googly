"""
Adapter dispatch — routes to the correct service-specific fetch function.
Each adapter returns a JSON-serialisable dict that gets stored in cached_data.
"""

_REGISTRY = {
    "google_trends": "adapters.google_trends",
    "google_sheets": "adapters.google_sheets",
    "ga4":           "adapters.ga4",
}


def fetch(adapter: str, config: dict) -> dict:
    module_path = _REGISTRY.get(adapter)
    if not module_path:
        raise ValueError(f"Unknown adapter '{adapter}'. Available: {list(_REGISTRY)}")
    import importlib
    module = importlib.import_module(module_path)
    return module.fetch(config)
