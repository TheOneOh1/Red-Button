"""
Service detection and management for ISCD.
Queries running processes by port, and performs graceful shutdown.
Linux-only: uses ss, /proc, and sudo kill.
"""

import asyncio
import os
import platform
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional

from app.config import get_config, ServiceEntry
from app.audit import log_action
from app.logger import get_logger


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class ServiceStatus:
    name: str
    port: int
    active: bool
    pid: Optional[int] = None
    command: Optional[str] = None
    uptime: Optional[str] = None  # human-readable
    start_time: Optional[str] = None  # ISO timestamp


# ---------------------------------------------------------------------------
# Platform guard
# ---------------------------------------------------------------------------

def _is_linux() -> bool:
    return platform.system() == "Linux"


# ---------------------------------------------------------------------------
# Service detection (Linux)
# ---------------------------------------------------------------------------

def _get_process_info_for_port(port: int) -> Optional[dict]:
    """
    Use `ss` to find PID listening on the given port.
    Returns dict with pid, command, start_time or None.
    """
    if not _is_linux():
        return None

    try:
        result = subprocess.run(
            ["ss", "-lptn", f"sport = :{port}"],
            capture_output=True, text=True, timeout=5,
        )
        output = result.stdout.strip()

        # Parse PID from ss output — look for pid=<number>
        pid_match = re.search(r"pid=(\d+)", output)
        if not pid_match:
            return None

        pid = int(pid_match.group(1))

        # Get command from /proc/<pid>/cmdline
        command = None
        cmdline_path = f"/proc/{pid}/cmdline"
        if os.path.exists(cmdline_path):
            with open(cmdline_path, "r") as f:
                command = f.read().replace("\x00", " ").strip()

        # Get start time from /proc/<pid>/stat
        start_time = None
        uptime_str = None
        stat_path = f"/proc/{pid}/stat"
        if os.path.exists(stat_path):
            try:
                # Get system boot time
                with open("/proc/uptime", "r") as f:
                    system_uptime = float(f.read().split()[0])

                # Get process start time (in clock ticks after boot)
                with open(stat_path, "r") as f:
                    stat_fields = f.read().split()
                    # Field 22 (0-indexed: 21) is starttime in clock ticks
                    start_ticks = int(stat_fields[21])

                clk_tck = os.sysconf("SC_CLK_TCK")
                process_start_seconds_after_boot = start_ticks / clk_tck

                # Calculate actual start time
                boot_time = datetime.now(timezone.utc).timestamp() - system_uptime
                process_start_ts = boot_time + process_start_seconds_after_boot
                start_dt = datetime.fromtimestamp(process_start_ts, tz=timezone.utc)
                start_time = start_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

                # Calculate uptime
                elapsed = datetime.now(timezone.utc).timestamp() - process_start_ts
                uptime_str = _format_uptime(elapsed)
            except (IndexError, ValueError, OSError):
                pass

        return {
            "pid": pid,
            "command": command,
            "start_time": start_time,
            "uptime": uptime_str,
        }
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None


def _format_uptime(seconds: float) -> str:
    """Format elapsed seconds into a human-readable uptime string."""
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m {seconds % 60}s"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h {minutes % 60}m"
    days = hours // 24
    return f"{days}d {hours % 24}h"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_all_services() -> List[ServiceStatus]:
    """Get status of all configured services."""
    cfg = get_config()
    results: List[ServiceStatus] = []

    for svc in cfg.services:
        info = _get_process_info_for_port(svc.port)
        if info:
            results.append(ServiceStatus(
                name=svc.name,
                port=svc.port,
                active=True,
                pid=info["pid"],
                command=info.get("command"),
                uptime=info.get("uptime"),
                start_time=info.get("start_time"),
            ))
        else:
            results.append(ServiceStatus(
                name=svc.name,
                port=svc.port,
                active=False,
            ))

    return results


def get_service_by_name(name: str) -> Optional[ServiceEntry]:
    """Look up a service by name from the config."""
    cfg = get_config()
    for svc in cfg.services:
        if svc.name == name:
            return svc
    return None


async def stop_service(name: str, username: str) -> dict:
    """
    Stop a service by name. Returns a result dict.

    Flow:
    1. Look up service in config
    2. Find PID on the configured port
    3. Send SIGTERM
    4. Wait kill_timeout_seconds
    5. If still alive, send SIGKILL
    6. Log action to audit
    """
    logger = get_logger()
    cfg = get_config()

    # 1. Look up service
    svc = get_service_by_name(name)
    if svc is None:
        return {"success": False, "error": f"Service '{name}' not found in config"}

    # 2. Check if running
    if not _is_linux():
        return {"success": False, "error": "Service management is only available on Linux"}

    info = _get_process_info_for_port(svc.port)
    if info is None:
        return {"success": False, "error": f"Service '{name}' is not running on port {svc.port}"}

    pid = info["pid"]
    logger.info(f"Stopping service '{name}' (port={svc.port}, pid={pid}) by user '{username}'")

    # 3. Send SIGTERM
    try:
        subprocess.run(
            ["sudo", "/bin/kill", "-15", str(pid)],
            capture_output=True, text=True, timeout=5, check=True,
        )
    except subprocess.CalledProcessError as e:
        error_msg = f"Failed to send SIGTERM to PID {pid}: {e.stderr.strip()}"
        logger.error(error_msg)
        log_action(username, name, svc.port, pid, "FAILED")
        return {"success": False, "error": error_msg}
    except subprocess.TimeoutExpired:
        logger.error(f"SIGTERM command timed out for PID {pid}")
        log_action(username, name, svc.port, pid, "FAILED")
        return {"success": False, "error": "Kill command timed out"}

    # 4. Wait for process to die
    timeout = cfg.service_management.kill_timeout_seconds
    for _ in range(timeout):
        await asyncio.sleep(1)
        if _get_process_info_for_port(svc.port) is None:
            logger.info(f"Service '{name}' stopped gracefully (SIGTERM)")
            log_action(username, name, svc.port, pid, "SIGTERM")
            return {"success": True, "result": "SIGTERM", "message": f"Service '{name}' stopped gracefully"}

    # 5. Still alive — force kill
    logger.warning(f"Service '{name}' did not stop after {timeout}s, sending SIGKILL")
    try:
        subprocess.run(
            ["sudo", "/bin/kill", "-9", str(pid)],
            capture_output=True, text=True, timeout=5, check=True,
        )
        await asyncio.sleep(1)

        if _get_process_info_for_port(svc.port) is None:
            logger.info(f"Service '{name}' killed forcefully (SIGKILL)")
            log_action(username, name, svc.port, pid, "SIGKILL")
            return {"success": True, "result": "SIGKILL", "message": f"Service '{name}' killed forcefully"}
        else:
            logger.error(f"Service '{name}' still running after SIGKILL")
            log_action(username, name, svc.port, pid, "FAILED")
            return {"success": False, "error": f"Service '{name}' could not be stopped"}

    except subprocess.CalledProcessError as e:
        error_msg = f"Failed to send SIGKILL to PID {pid}: {e.stderr.strip()}"
        logger.error(error_msg)
        log_action(username, name, svc.port, pid, "FAILED")
        return {"success": False, "error": error_msg}
