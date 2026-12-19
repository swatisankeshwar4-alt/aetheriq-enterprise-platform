"""Safe, read-only Databricks workspace preflight & discovery script.

Run tomorrow after receiving your hackathon workspace & profile:
    python3.14.exe databricks/workspace_preflight.py --profile <YOUR_PROFILE>

Never creates, modifies, or overwrites any workspace resources.
Never logs or prints secrets/tokens.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from typing import Any


def _run_cli(args: list[str]) -> tuple[bool, Any]:
    try:
        proc = subprocess.run(
            ["databricks", *args, "--output", "json"],
            capture_output=True,
            text=True,
            timeout=25,
            check=False,
        )
        if proc.returncode != 0:
            return False, proc.stderr.strip() or proc.stdout.strip()
        return True, json.loads(proc.stdout) if proc.stdout.strip() else {}
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Databricks workspace preflight inspector.")
    parser.add_argument("--profile", required=False, help="Databricks CLI profile name (explicitly chosen).")
    args = parser.parse_args()

    ok_profiles, profiles = _run_cli(["auth", "profiles"])
    print("1. Available Auth Profiles:")
    if ok_profiles:
        print(json.dumps(profiles, indent=2))
    else:
        print(f"   Unable to list profiles: {profiles}")

    if not args.profile:
        print("\nPass --profile <PROFILE> to inspect workspace URL, catalogs, warehouses, and endpoints.")
        return 0

    profile_flag = ["--profile", args.profile]
    checks = [
        ("2. Current User & Auth", ["current-user", "me", *profile_flag]),
        ("3. Unity Catalogs", ["catalogs", "list", *profile_flag]),
        ("4. SQL Warehouses", ["warehouses", "list", *profile_flag]),
        ("5. Compute Clusters", ["clusters", "list", *profile_flag]),
        ("6. Serving Endpoints", ["serving-endpoints", "list", *profile_flag]),
    ]

    for title, cmd in checks:
        ok, payload = _run_cli(cmd)
        print(f"\n=== {title} ===")
        if ok:
            print(json.dumps(payload, indent=2)[:1800])
        else:
            print(f"   [WARN] {payload}")

    print("\nPreflight complete. Confirm target catalog/schema/warehouse with user before creating any resources.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
