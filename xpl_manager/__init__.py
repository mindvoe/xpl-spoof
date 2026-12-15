"""XPL Profile Manager - A tool for managing XPrivacyLua spoofing profiles."""

from .config import (
    PACKAGE_NAME,
    XPL_PACKAGE,
    DB_PATH_WINDOWS,
    PROFILES_DIR,
    VERSION,
    APP_NAME,
)

__version__ = VERSION
__app_name__ = APP_NAME
__package_name__ = PACKAGE_NAME

__all__ = [
    "PACKAGE_NAME",
    "XPL_PACKAGE",
    "DB_PATH_WINDOWS",
    "PROFILES_DIR",
    "VERSION",
    "APP_NAME",
]