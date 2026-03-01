from __future__ import annotations

import argparse
import datetime as dt
import shlex
import subprocess
import sys
import time


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Gmail spam classification once per day")
    parser.add_argument("--time", default="02:00", help="Daily local time in HH:MM (24h)")
    parser.add_argument("--python", default=sys.executable, help="Python executable to run classify_gmail.py")
    parser.add_argument("--classify-args", default="", help="Extra args passed to classify_gmail.py")
    parser.add_argument("--run-now", action="store_true", help="Run immediately once before scheduling")
    return parser.parse_args()


def next_run(now: dt.datetime, hhmm: str) -> dt.datetime:
    hour, minute = map(int, hhmm.split(":"))
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate <= now:
        candidate = candidate + dt.timedelta(days=1)
    return candidate


def run_once(python_exec: str, classify_args: str) -> int:
    cmd = [python_exec, "classify_gmail.py"]
    if classify_args.strip():
        cmd.extend(shlex.split(classify_args.strip()))

    print(f"Running: {' '.join(cmd)}")
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


def main() -> None:
    args = parse_args()

    if args.run_now:
        code = run_once(args.python, args.classify_args)
        if code != 0:
            print(f"Immediate run failed with exit code {code}")

    while True:
        now = dt.datetime.now()
        scheduled = next_run(now, args.time)
        wait_seconds = (scheduled - now).total_seconds()

        print(f"Next run at: {scheduled.isoformat(timespec='seconds')}")
        time.sleep(wait_seconds)

        code = run_once(args.python, args.classify_args)
        if code != 0:
            print(f"Scheduled run failed with exit code {code}")


if __name__ == "__main__":
    main()
