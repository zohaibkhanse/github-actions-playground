import os
import platform
import shutil
import socket
import sys


def get_os_release() -> dict[str, str]:
    path = "/etc/os-release"
    data: dict[str, str] = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    key, val = line.split("=", 1)
                    data[key] = val.strip('"')
    return data


def get_mem_info_gb() -> tuple[float | None, float | None]:
    meminfo = "/proc/meminfo"
    if not os.path.exists(meminfo):
        return None, None
    values: dict[str, int] = {}
    with open(meminfo, encoding="utf-8") as f:
        for line in f:
            parts = line.split(":")
            if len(parts) == 2:
                key = parts[0].strip()
                num = parts[1].strip().split()[0]
                if num.isdigit():
                    values[key] = int(num)
    total_kb = values.get("MemTotal")
    avail_kb = values.get("MemAvailable")
    total_gb = round(total_kb / (1024 * 1024), 2) if total_kb else None
    avail_gb = round(avail_kb / (1024 * 1024), 2) if avail_kb else None
    return total_gb, avail_gb


def main() -> None:
    os_release = get_os_release()
    total_mem, avail_mem = get_mem_info_gb()
    disk = shutil.disk_usage("/")

    details = {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "distro_pretty_name": os_release.get("PRETTY_NAME", "N/A"),
        "hostname": socket.gethostname(),
        "cpu_count": os.cpu_count(),
        "ram_total_gb": total_mem,
        "ram_available_gb": avail_mem,
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "disk_free_gb": round(disk.free / (1024**3), 2),
        "python_version": sys.version.split()[0],
        "runner_os": os.environ.get("RUNNER_OS", "N/A"),
        "runner_arch": os.environ.get("RUNNER_ARCH", "N/A"),
        "runner_environment": os.environ.get("RUNNER_ENVIRONMENT", "N/A"),
        "image_os": os.environ.get("ImageOS", "N/A"),
        "image_version": os.environ.get("ImageVersion", "N/A"),
    }

    print("=== GitHub Actions Runner OS Details ===")
    for k, v in details.items():
        print(f"{k:20}: {v}")


if __name__ == "__main__":
    main()