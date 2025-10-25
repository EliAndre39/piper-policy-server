"""Piper policy server package."""

from importlib import metadata


def __getattr__(name: str):
    if name == "__version__":
        try:
            return metadata.version("piper-policy-server")
        except metadata.PackageNotFoundError:  # type: ignore[attr-defined]
            return "0.0.0"
    raise AttributeError(name)


__all__ = ["__version__"]
