import argparse
import json
import os
import shutil
from pathlib import Path


def get_ram_gb() -> tuple[float | None, float | None]:
    meminfo = "/proc/meminfo"
    if not os.path.exists(meminfo):
        return None, None

    values: dict[str, int] = {}
    with open(meminfo, encoding="utf-8") as handle:
        for line in handle:
            if ":" not in line:
                continue
            key, rest = line.split(":", 1)
            parts = rest.strip().split()
            if parts and parts[0].isdigit():
                values[key.strip()] = int(parts[0])

    total_kb = values.get("MemTotal")
    avail_kb = values.get("MemAvailable")
    total_gb = round(total_kb / (1024**2), 2) if total_kb else None
    avail_gb = round(avail_kb / (1024**2), 2) if avail_kb else None
    return total_gb, avail_gb


def get_cgroup_v2_relpath() -> str | None:
    cgroup_proc = Path("/proc/self/cgroup")
    if not cgroup_proc.exists():
        return None

    fallback_path: str | None = None
    for raw_line in cgroup_proc.read_text(encoding="utf-8").splitlines():
        parts = raw_line.split(":", 2)
        if len(parts) != 3:
            continue
        hierarchy_id, controllers, relpath = parts
        # Unified cgroup v2 entry uses "0::/..."
        if hierarchy_id == "0" and controllers == "":
            return relpath.lstrip("/")
        if controllers == "":
            fallback_path = relpath.lstrip("/")

    return fallback_path


def _find_nearest_cgroup_file(root: Path, relpath: str, filename: str) -> tuple[str | None, str | None]:
    current = root / relpath if relpath else root
    mount_root = root.resolve()

    while True:
        candidate = current / filename
        if candidate.exists():
            value = candidate.read_text(encoding="utf-8").strip()
            if value != "max":
                return value, str(candidate)
        if current.resolve() == mount_root or current == Path("/"):
            break
        current = current.parent

    leaf = (root / relpath if relpath else root) / filename
    if leaf.exists():
        return leaf.read_text(encoding="utf-8").strip(), str(leaf)
    return None, None


def get_cgroup_v2_limits() -> dict[str, object]:
    root = Path("/sys/fs/cgroup")
    result: dict[str, object] = {
        "cgroup_v2_detected": False,
        "cgroup_relpath": None,
        "cgroup_memory_max_bytes": None,
        "cgroup_memory_max_gb": None,
        "cgroup_memory_source": None,
        "cgroup_cpu_quota_us": None,
        "cgroup_cpu_period_us": None,
        "cgroup_cpu_effective_cores": None,
        "cgroup_cpu_source": None,
    }

    if not (root / "cgroup.controllers").exists():
        return result

    relpath = get_cgroup_v2_relpath()
    if relpath is None:
        return result

    result["cgroup_v2_detected"] = True
    result["cgroup_relpath"] = relpath or "/"

    mem_raw, mem_src = _find_nearest_cgroup_file(root, relpath, "memory.max")
    if mem_raw is not None:
        result["cgroup_memory_source"] = mem_src
        if mem_raw != "max" and mem_raw.isdigit():
            mem_bytes = int(mem_raw)
            result["cgroup_memory_max_bytes"] = mem_bytes
            result["cgroup_memory_max_gb"] = round(mem_bytes / (1024**3), 2)

    cpu_raw, cpu_src = _find_nearest_cgroup_file(root, relpath, "cpu.max")
    if cpu_raw is not None:
        result["cgroup_cpu_source"] = cpu_src
        parts = cpu_raw.split()
        if len(parts) == 2:
            quota_s, period_s = parts
            if period_s.isdigit() and int(period_s) > 0:
                period_us = int(period_s)
                result["cgroup_cpu_period_us"] = period_us
                if quota_s != "max" and quota_s.isdigit():
                    quota_us = int(quota_s)
                    result["cgroup_cpu_quota_us"] = quota_us
                    result["cgroup_cpu_effective_cores"] = round(quota_us / period_us, 2)

    return result


def write_github_output(metrics: dict[str, object]) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as out:
        for key, value in metrics.items():
            serialized = "" if value is None else str(value)
            out.write(f"{key}={serialized}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check runner CPU, RAM, and disk capacity.")
    parser.add_argument("--min-cpu", type=int, default=1)
    parser.add_argument("--min-ram-gb", type=float, default=0.0)
    parser.add_argument("--min-disk-gb", type=float, default=0.0)
    parser.add_argument("--json", action="store_true", help="Print JSON summary")
    args = parser.parse_args()

    disk = shutil.disk_usage("/")
    ram_total_gb, ram_available_gb = get_ram_gb()
    host_cpu_count = os.cpu_count() or 0
    cgroup = get_cgroup_v2_limits()

    cgroup_cores = cgroup["cgroup_cpu_effective_cores"]
    effective_cpu = (
        min(float(host_cpu_count), float(cgroup_cores))
        if isinstance(cgroup_cores, (int, float))
        else float(host_cpu_count)
    )

    cgroup_mem_gb = cgroup["cgroup_memory_max_gb"]
    effective_ram_gb = (
        min(ram_available_gb, float(cgroup_mem_gb))
        if ram_available_gb is not None and isinstance(cgroup_mem_gb, (int, float))
        else ram_available_gb
    )

    metrics: dict[str, object] = {
        "cpu_count": host_cpu_count,
        "effective_cpu_cores": round(effective_cpu, 2),
        "ram_total_gb": ram_total_gb,
        "ram_available_gb": ram_available_gb,
        "effective_ram_gb": round(effective_ram_gb, 2) if effective_ram_gb is not None else None,
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "disk_free_gb": round(disk.free / (1024**3), 2),
        **cgroup,
    }

    write_github_output(metrics)

    if args.json:
        print(json.dumps(metrics, indent=2))
    else:
        for key, value in metrics.items():
            print(f"{key}: {value}")

    failures: list[str] = []
    if effective_cpu < args.min_cpu:
        failures.append(f"effective_cpu_cores {effective_cpu} < {args.min_cpu}")
    if effective_ram_gb is not None and effective_ram_gb < args.min_ram_gb:
        failures.append(f"effective_ram_gb {effective_ram_gb} < {args.min_ram_gb}")
    if float(metrics["disk_free_gb"]) < args.min_disk_gb:
        failures.append(f"disk_free_gb {metrics['disk_free_gb']} < {args.min_disk_gb}")

    if failures:
        print("CAPACITY CHECK FAILED:", ", ".join(failures))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())