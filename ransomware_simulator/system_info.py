from __future__ import annotations

import getpass
import os
import platform

import psutil


def collect_system_info() -> dict[str, str]:
    return {
        "computer_name": platform.node() or os.environ.get("COMPUTERNAME", "unknown"),
        "os": f"{platform.system()} {platform.release()}",
        "username": getpass.getuser(),
        "cpu": f"{psutil.cpu_percent(interval=0.1):.1f}%",
        "memory": f"{psutil.virtual_memory().percent:.1f}%",
    }
