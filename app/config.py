"""
Configuration loader for ISCD.
Parses YAML config files into typed dataclasses.
"""

import os
import yaml
from dataclasses import dataclass, field
from typing import List

# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class ServiceEntry:
    name: str
    port: int


@dataclass
class UserEntry:
    username: str
    password_hash: str


@dataclass
class AppSettings:
    host: str = "0.0.0.0"
    port: int = 8080
    session_timeout_minutes: int = 60
    secret_key: str = "change-me-to-a-random-secret-key"


@dataclass
class ServiceManagementSettings:
    kill_timeout_seconds: int = 10


@dataclass
class LoggingSettings:
    log_dir: str = "logs"
    audit_log: str = "audit.log"
    app_log: str = "app.log"


@dataclass
class AppConfig:
    app: AppSettings = field(default_factory=AppSettings)
    service_management: ServiceManagementSettings = field(default_factory=ServiceManagementSettings)
    logging: LoggingSettings = field(default_factory=LoggingSettings)
    services: List[ServiceEntry] = field(default_factory=list)
    users: List[UserEntry] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CONFIG_DIR = os.path.join(_BASE_DIR, "config")


def _load_yaml(filename: str) -> dict:
    path = os.path.join(_CONFIG_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config() -> AppConfig:
    """Load all configuration files and return a unified AppConfig."""

    # --- app.yaml ---
    app_raw = _load_yaml("app.yaml")
    app_settings = AppSettings(**app_raw.get("app", {}))
    svc_mgmt = ServiceManagementSettings(**app_raw.get("service_management", {}))
    log_settings = LoggingSettings(**app_raw.get("logging", {}))

    # --- services.yaml ---
    svc_raw = _load_yaml("services.yaml")
    services = [ServiceEntry(**s) for s in svc_raw.get("services", [])]

    # --- users.yaml ---
    usr_raw = _load_yaml("users.yaml")
    users = [UserEntry(**u) for u in usr_raw.get("users", [])]

    return AppConfig(
        app=app_settings,
        service_management=svc_mgmt,
        logging=log_settings,
        services=services,
        users=users,
    )


# Singleton – populated on first access
_config: AppConfig | None = None


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = load_config()
    return _config
