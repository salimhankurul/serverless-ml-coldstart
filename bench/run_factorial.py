"""Run a set of configurations in random order: deploy -> measure -> CloudWatch cross-check -> delete.

Each configuration is deployed as its own stack (scripts/deploy.sh), measured with
bench/driver.py, its REPORT lines are exported from CloudWatch Logs and compared with the
lines the driver captured, and the stack is deleted. The run order (seeded shuffle), worker and
UTC timestamps of every configuration are appended to <out-dir>/schedule.csv, so time-of-day and
day effects can be analysed. Run scripts/cleanup.sh afterwards (removes the artifact bucket).

Usage:
  .venv/bin/python bench/run_factorial.py --models m1_gbt m2_mobilenetv2 m3_distilbert \
      --archs x86_64 arm64 --mems 512 1024 1769 3008 10240 --seed 20261129 --workers 3 \
      --session zip-s1 --out-dir data/raw/factorial
"""
import argparse
import csv
import json
import queue
import random
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "citf7001"
lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def config_id(model, arch, pack, mem):
    return f"{model.split('_')[0]}-{'x86' if arch == 'x86_64' else 'arm'}-{pack}-{mem}"


def log(msg):
    with lock:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def run(cmd, logfile):
    with open(logfile, "a", encoding="utf-8") as f:
        f.write(f"\n$ {' '.join(cmd)}\n")
        f.flush()
        return subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode


def export_reports(logs, group, start_ms, expected, out_path, timeout_s=180):
    """Fetch REPORT lines from CloudWatch until all expected lines are visible."""
    deadline = time.time() + timeout_s
    lines = []
    while True:
        lines, token = [], None
        while True:
            kw = dict(logGroupName=group, startTime=start_ms, filterPattern='"REPORT RequestId"')
            if token:
                kw["nextToken"] = token
            resp = logs.filter_log_events(**kw)
            lines += [e["message"].rstrip("\n") for e in resp["events"]]
            token = resp.get("nextToken")
            if not token:
                break
        if len(lines) >= expected or time.time() > deadline:
            break
        time.sleep(10)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def worker(wid, q, args, sched_path, logs_client, cf_client):
    while True:
        try:
            order, model, arch, pack, mem = q.get_nowait()
        except queue.Empty:
            return
        cid = config_id(model, arch, pack, mem)
        fn = f"{PREFIX}-{cid}"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        raw = args.out_dir / f"{cid}_{stamp}.jsonl"
        cw = args.out_dir / f"{cid}_{stamp}_cloudwatch_REPORT.txt"
        oplog = args.log_dir / f"{cid}_{stamp}.log"
        row = {"session": args.session, "order": order, "worker": wid, "config_id": cid,
               "model": model, "architecture": arch, "packaging": pack, "memory_mb": mem,
               "deploy_start_utc": now(), "run_start_utc": "", "run_end_utc": "",
               "raw_file": raw.name, "driver_records": "", "cloudwatch_reports": "",
               "cloudwatch_match": "", "status": ""}
        log(f"w{wid} #{order} {cid}: deploy")
        status = "ok"
        if run(["scripts/deploy.sh", model, arch, str(mem), pack], oplog) != 0:
            status = "deploy_failed"
        else:
            row["run_start_utc"] = now()
            start_ms = int(time.time() * 1000) - 5000
            log(f"w{wid} #{order} {cid}: measure")
            rc = run([sys.executable, "bench/driver.py", "--function-name", fn, "--config-id", cid,
                      "--cold", str(args.cold), "--warm", str(args.warm), "--out", str(raw)], oplog)
            row["run_end_utc"] = now()
            if rc != 0:
                status = "driver_failed"
            if raw.exists():
                recs = [json.loads(l) for l in raw.read_text(encoding="utf-8").splitlines()]
                row["driver_records"] = len(recs)
                driver_lines = {r["report_line"] for r in recs if r.get("report_line")}
                cw_lines = export_reports(logs_client, f"/aws/lambda/{fn}", start_ms, len(recs), cw)
                row["cloudwatch_reports"] = len(cw_lines)
                # The driver strips the trailing tab of each REPORT line; compare without it.
                row["cloudwatch_match"] = driver_lines <= {l.rstrip() for l in cw_lines}
        log(f"w{wid} #{order} {cid}: delete stack ({status})")
        cf_client.delete_stack(StackName=fn)
        try:
            cf_client.get_waiter("stack_delete_complete").wait(
                StackName=fn, WaiterConfig={"Delay": 10, "MaxAttempts": 60})
        except Exception as e:  # cleanup.sh catches anything left
            log(f"w{wid} {cid}: stack delete wait failed: {e}")
        row["status"] = status
        with lock:
            new = not sched_path.exists()
            with sched_path.open("a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(row.keys()))
                if new:
                    w.writeheader()
                w.writerow(row)
        log(f"w{wid} #{order} {cid}: done {status} records={row['driver_records']} "
            f"cw={row['cloudwatch_reports']} match={row['cloudwatch_match']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--archs", nargs="+", default=["x86_64", "arm64"])
    ap.add_argument("--mems", nargs="+", type=int, default=[512, 1024, 1769, 3008, 10240])
    ap.add_argument("--packagings", nargs="+", default=["zip"], choices=["zip", "img"])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--cold", type=int, default=30)
    ap.add_argument("--warm", type=int, default=100)
    ap.add_argument("--session", required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--log-dir", type=Path, default=ROOT / "build" / "logs")
    ap.add_argument("--profile", default="personal")
    ap.add_argument("--region", default="eu-central-1")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.log_dir.mkdir(parents=True, exist_ok=True)

    configs = [(m, a, p, mem) for m in args.models for a in args.archs
               for p in args.packagings for mem in args.mems]
    random.Random(args.seed).shuffle(configs)
    q = queue.Queue()
    for i, (m, a, p, mem) in enumerate(configs, 1):
        q.put((i, m, a, p, mem))
    log(f"session {args.session}: {len(configs)} configurations, seed {args.seed}, "
        f"order: {', '.join(config_id(*c) for c in configs)}")

    session = boto3.Session(profile_name=args.profile, region_name=args.region)
    logs_client, cf_client = session.client("logs"), session.client("cloudformation")
    sched_path = args.out_dir / f"schedule_{args.session}.csv"
    threads = [threading.Thread(target=worker, args=(w + 1, q, args, sched_path, logs_client, cf_client))
               for w in range(args.workers)]
    for t in threads:
        t.start()
        time.sleep(20)  # stagger the first deploys
    for t in threads:
        t.join()
    log("all configurations finished; now run scripts/cleanup.sh")


if __name__ == "__main__":
    main()
