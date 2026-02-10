"""
Audit logger for ISCD.
Appends JSON-lines entries to the audit log file.
"""

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.config import get_config


def _audit_log_path() -> str:
    cfg = get_config()
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    log_dir = os.path.join(base, cfg.logging.log_dir)
    os.makedirs(log_dir, exist_ok=True)
    return os.path.join(log_dir, cfg.logging.audit_log)


def log_action(
    user: str,
    service: str,
    port: int,
    pid: int | None,
    result: str,
) -> None:
    """Append an audit entry as a JSON line."""
    entry = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "user": user,
        "service": service,
        "port": port,
        "pid": pid,
        "result": result,
    }
    path = _audit_log_path()
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def read_audit_log(limit: int = 100) -> List[Dict[str, Any]]:
    """Read the last *limit* audit entries (newest first)."""
    path = _audit_log_path()
    if not os.path.exists(path):
        return []

    entries: list[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    # Return newest first, limited
    return list(reversed(entries))[:limit]
