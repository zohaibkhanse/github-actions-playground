import argparse
import json
import os
import shutil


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


def write_github_output(metrics: dict[str, object]) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as out:
        for key, value in metrics.items():
            out.write(f"{key}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check runner CPU, RAM, and disk capacity.")
    parser.add_argument("--min-cpu", type=int, default=1)
    parser.add_argument("--min-ram-gb", type=float, default=0.0)
    parser.add_argument("--min-disk-gb", type=float, default=0.0)
    parser.add_argument("--json", action="store_true", help="Print JSON summary")
    args = parser.parse_args()

    disk = shutil.disk_usage("/")
    ram_total_gb, ram_available_gb = get_ram_gb()

    metrics = {
        "cpu_count": os.cpu_count() or 0,
        "ram_total_gb": ram_total_gb,
        "ram_available_gb": ram_available_gb,
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "disk_free_gb": round(disk.free / (1024**3), 2),
    }

    write_github_output(metrics)

    if args.json:
        print(json.dumps(metrics, indent=2))
    else:
        for key, value in metrics.items():
            print(f"{key}: {value}")

    failures: list[str] = []
    if metrics["cpu_count"] < args.min_cpu:
        failures.append(f"cpu_count {metrics['cpu_count']} < {args.min_cpu}")
    if ram_available_gb is not None and ram_available_gb < args.min_ram_gb:
        failures.append(f"ram_available_gb {ram_available_gb} < {args.min_ram_gb}")
    if metrics["disk_free_gb"] < args.min_disk_gb:
        failures.append(f"disk_free_gb {metrics['disk_free_gb']} < {args.min_disk_gb}")

    if failures:
        print("CAPACITY CHECK FAILED:", ", ".join(failures))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())