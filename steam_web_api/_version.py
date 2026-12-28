"""Version number."""

from importlib.metadata import PackageNotFoundError, version

# The distribution name differs from the import name (steam_web_api).
PACKAGE = "python-steam-api"

try:
    __version__ = version(PACKAGE)
except PackageNotFoundError:  # running from a source checkout that is not installed
    __version__ = "0.0.0+unknown"
