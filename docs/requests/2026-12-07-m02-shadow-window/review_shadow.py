"""Read-only review of the five authorized natural nights (Shanghai time)."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

DAYS = ("2026-11-23", "2026-11-25", "2026-11-26", "2026-12-07", "2026-12-08")
ZONE = ZoneInfo("Asia/Shanghai")
ACCOUNT = "m02-futures-observation-v2-shadow"
ENGINE = "e30cb3ebac3a33fcd557c8b223a9abdccc1d49f54fdc63d7a26e5f1ffd3c963b"
SPEC = "2f1d9f11942bf3de42e6eb7c2c3cd6ea4cd114b5f676166cc439b4f4a51f42e9"
COMMIT = "c71be792701a37cf457f006c1735ba4b17bf3484"
GENESIS = "eaa4acf932853c930fe06e16e279c32e88caa3f66b7e4c9eee57e183394a2e17"
HISTORICAL = {
    "2026-11-23": ("52487aa95e00b3cbe76125d203001f63f34d38d418f1a097aa7cb2d7d9fd17dc",
                   "db53e7180d22b88e302c7d88f97ae86a9e4475dd58ff103fb3df26bccdd44804"),
    "2026-11-25": ("960919cfe668313d748fa22f8243350541df5c7f34b55ee4f61afd8377f7ecf4",
                   "eff8f6f3a1c44dec23b1a1ab02332b3155f1b09be470c91e34ee671a7030e4ac"),
    "2026-11-26": ("26019ee7bc3c24b716f4980226b740544c5a02312a28dccae55e741634ba2e1e",
                   "8c645e8b4b8b5d735b2061fa0dfbc70ddb6de8ef1c14f0f8c41bea5d9c0bceac"),
}
CHECKS = set("shape policy target_binding execution_prices tradability sizing trades fees settle_vs_db pnl nav row".split())


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local_time(value):
    stamp = datetime.fromisoformat(value)
    require(stamp.utcoffset() is not None, "timestamp lacks timezone")
    return stamp.astimezone(ZONE)


def review_day(jobs, day):
    root = jobs / "m02-futures-v2"
    state = root / "state-shadow"
    package = root / "targets" / day
    manifest = json.loads((package / "manifest.json").read_bytes())
    precheck = json.loads((package / "precheck.json").read_bytes())
    csv_sha = sha(package / "targets.csv")
    interval = manifest["interval"]
    available = local_time(manifest["source_receipt"]["available_at"])
    require(manifest["status"] == "ready" and day == manifest["trade_date"] == interval["trade_date"]
            and csv_sha == manifest["source_receipt"]["csv_sha256"]
            and local_time(interval["start_at"]) <= available <= local_time(interval["execution_at"]),
            "target package not ready in execution window")
    require(day == precheck["trade_date"] and precheck["spec_table_sha256"] == SPEC
            and precheck["ok"] is True and precheck["spec_missing"] == {} and precheck["expiry_alerts"] == [],
            "morning precheck failed")
    path = state / "verdicts" / (day + ".json")
    verdict = json.loads(path.read_bytes())
    require(verdict["status"] == "PASS" and verdict["mode"] == "commit" and verdict["today"] == day
            and verdict["account_id"] == ACCOUNT and verdict["engine_sha256"] == ENGINE
            and verdict["spec_table_sha256"] == SPEC and verdict["commit"] == COMMIT
            and verdict["alerts"] == [], "nightly gate failed")
    row, = verdict["rows"]
    start, end = (local_time(verdict[key]) for key in ("started_at", "finished_at"))
    require(start.date().isoformat() == end.date().isoformat() == day and start <= end
            and (21, 10) <= (start.hour, start.minute) < (23, 55), "not a same-night advance")
    require(row["trade_date"] == day and row["target_status"] == "valid"
            and row["target_csv_sha256"] == csv_sha and local_time(row["target_available_at"]) == available
            and row["signal_date"] == interval["signal_date"] == precheck["signal_date"], "target binding failed")
    acceptance_path = jobs / "m02-acceptance" / ("futures-v2-shadow-" + day + ".json")
    receipt = json.loads(acceptance_path.read_bytes())
    checked = local_time(receipt["generated_at"])
    require(receipt["schema"] == "m02-acceptance-futures-v2.v1" and receipt["account"] == ACCOUNT
            and receipt["store"] == str(state / "account.sqlite") and receipt["trade_date"] == day
            and checked.date().isoformat() == day and (checked.hour, checked.minute) >= (23, 55)
            and end <= checked and receipt["status"] == "PASS" and set(receipt["checks"]) == CHECKS
            and all(c["ok"] is True for c in receipt["checks"].values()), "independent gate failed")
    require(all(row[key] == receipt["numbers"][key] for key in ("daily_return", "unit_nav", "target_status")),
            "independent numbers differ")
    digests = sha(path), sha(acceptance_path)
    if day in HISTORICAL:
        require(digests == HISTORICAL[day], "historical originals changed")
    return dict(day=day, status="PASS", nightly_at=end.isoformat(), accepted_at=checked.isoformat(),
                checks=len(CHECKS), target_status=row["target_status"], unit_nav=row["unit_nav"],
                verdict_sha256=digests[0], acceptance_sha256=digests[1])


def inspect(jobs, days):
    require(sha(jobs / "m02-futures-v2/state-shadow/account.sqlite.genesis.json") == GENESIS,
            "shadow genesis changed")
    results = []
    for day in days:
        try:
            results.append(review_day(jobs, day))
        except (KeyError, TypeError, ValueError, OSError) as exc:
            results.append(dict(day=day, status="OPEN", reason=str(exc)))
    return results


def review(jobs, days):
    results = inspect(jobs, days)
    for row in results:
        require(row["status"] == "PASS", f"{row['day']} {row.get('reason', '')}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("count", type=int, choices=(3, 4, 5), default=5, nargs="?")
    args = parser.parse_args()
    rows = inspect(Path.home() / "jobs", DAYS[:args.count])
    passed = sum(row["status"] == "PASS" for row in rows)
    print(json.dumps(dict(observed_at=datetime.now(ZONE).isoformat(), passed=passed,
                          required=args.count, nights=rows), indent=2, ensure_ascii=False))
    raise SystemExit(0 if passed == args.count else 2)
