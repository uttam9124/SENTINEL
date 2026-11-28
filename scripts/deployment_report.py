import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent

REPORT_DIR = PROJECT_DIR / "rollback" / "reports"

REPORT_FILE = REPORT_DIR / "deployments.jsonl"


def main():
    parser = argparse.ArgumentParser(
        description="SENTINEL Deployment Reporting System"
    )

    parser.add_argument("--previous", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--active", required=True)

    parser.add_argument(
        "--status",
        required=True,
        choices=[
            "DEPLOYMENT_SUCCESS",
            "DEPLOYMENT_REJECTED",
            "ROLLBACK_SUCCESS",
            "ROLLBACK_FAILED",
        ],
    )

    parser.add_argument(
        "--duration",
        required=True,
        type=int,
    )

    parser.add_argument(
        "--exit-code",
        required=True,
        type=int,
        choices=[0, 1, 2],
    )

    args = parser.parse_args()

    if args.duration < 0:
        parser.error("Duration cannot be negative")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "project": "SENTINEL",
        "component": "deployment-rollback",
        "previous_version": args.previous,
        "target_version": args.target,
        "active_version": args.active,
        "status": args.status,
        "duration_seconds": args.duration,
        "exit_code": args.exit_code,
    }

    with REPORT_FILE.open(
        "a", encoding="utf-8"
    ) as file:
        file.write(json.dumps(report) + "\n")

    print("========================================")
    print("SENTINEL DEPLOYMENT REPORT SAVED")
    print("========================================")
    print(json.dumps(report, indent=4))
    print(f"Report file: {REPORT_FILE}")


if __name__ == "__main__":
    main()
