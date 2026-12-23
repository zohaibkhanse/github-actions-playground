# GitHub-runner-capacity-gate

Preflight capacity checks for GitHub Actions runners using Python. Validates host CPU, RAM, and disk space alongside Linux cgroup v2 `memory.max` and `cpu.max` quotas before running heavy Docker builds, test suites, or ML workloads.

## Repository Layout

```text
.
├── .github/
│   └── workflows/
│       ├── capacity-gate.yml   # Preflight gate job + outputs + downstream build job
│       └── runner-info.yml     # Manual OS/hardware inspector across runner images
└── scripts/
    ├── capacity_check.py       # Host + cgroup v2 capacity gate & GITHUB_OUTPUT writer
    └── runner_info.py          # Runner OS, kernel, memory, disk, and env summary
```
