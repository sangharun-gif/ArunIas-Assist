"""SSL utilities for secure HTTPS requests."""

import ssl


def _ssl_context():
    """Create SSL context with certifi CA bundle if available."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


_SSL = _ssl_context()
