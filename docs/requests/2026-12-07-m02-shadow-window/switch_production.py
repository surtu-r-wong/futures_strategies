"""Manual Debian switch for the December 7/8 shadow window."""
import argparse
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

from review_shadow import DAYS, ENGINE, SPEC, review, sha

JOBS = Path.home() / 'jobs'
BASE = JOBS / 'm02-futures-v2'
BUILD = BASE / 'config/reschedule-20261207'
RELEASE = (BASE / 'current').resolve()
PREPARED = BUILD / 'prepared-production/account.sqlite'
LIVE = BASE / 'state-production/account.sqlite'
ACCOUNT = 'm02-futures-observation-v2'
CONFIG = '89695c4a369741409417efb8b5f3be1f8bbff48a43dc65b170ed0908bcef3404'
CALENDAR = 'feacc0d68c2e91d04a65638b6b4b1ef6b0c3542615b44e1c53efbbf54f0c41a2'
COMMIT = 'c71be792701a37cf457f006c1735ba4b17bf3484'
ZONE = ZoneInfo('Asia/Shanghai')
FIRST = '2026-12-09'
FROM = datetime(2026, 12, 7, 23, 55, tzinfo=ZONE)
DEADLINE = datetime(2026, 12, 8, 15, tzinfo=ZONE)
OPENING = datetime(2026, 12, 9, 8, 30, tzinfo=ZONE)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def genesis_receipt(store):
    return Path(str(store) + '.genesis.json')


def verify_store(path):
    from forward_account.contracts import digest
    from forward_account.store import _account, _references, connection, read_status
    receipt = json.loads(genesis_receipt(path).read_bytes())
    require(receipt['account_id'] == ACCOUNT and receipt['config_hash'] == CONFIG and
            receipt['calendar_sha256'] == CALENDAR and receipt['engine_hash'] == ENGINE and
            receipt['spec_table_sha256'] == SPEC and
            receipt['release']['commit'] == COMMIT and receipt['all_pass'] and
            set(receipt['gates']) == {'G1_anti_backfill', 'G2_session_order', 'G3_identity', 'G4_target_window'} and
            all(g['pass'] for g in receipt['gates'].values()) and
            FROM <= datetime.fromisoformat(receipt['initial_at']) <= DEADLINE,
            'unexpected production genesis')
    with connection(path, readonly=True) as con:
        config, calendar, revision = _references(con, _account(con, ACCOUNT))
        require(revision == 0 and digest(config) == CONFIG and digest(calendar) == CALENDAR,
                'unexpected stored production configuration')
    status = read_status(path, ACCOUNT)
    require(status['engine_sha256'] == ENGINE and status['next_interval']['trade_date'] == FIRST
            and status['state']['initialized_at'] == receipt['initial_at'], 'unexpected store or first interval')


def prepare():
    from forward_account.contracts import digest
    from forward_account.store import engine_fingerprint
    release_commit = subprocess.check_output(['git','-C',str(RELEASE),'rev-parse','HEAD'],text=True).strip()
    require(release_commit == COMMIT and engine_fingerprint() == ENGINE, 'release changed')
    cfg = BUILD/'candidate-production/account.config.json'
    cal = BUILD/'candidate-production/calendar.json'
    config = json.loads(cfg.read_bytes())
    require(digest(config) == CONFIG and digest(json.loads(cal.read_bytes())) == config['calendar_sha256'] == CALENDAR,
            'approved production build changed')
    PREPARED.parent.mkdir(mode=0o700,exist_ok=True)
    if not PREPARED.exists():
        with tempfile.TemporaryDirectory(dir=PREPARED.parent) as temp:
            candidate = Path(temp) / 'account.sqlite'
            subprocess.run([sys.executable,'-B',str(RELEASE/'scripts/m02_v2_genesis.py'),
                            '--state',str(candidate),'--config',str(cfg),'--calendar',str(cal),
                            '--expect-first',FIRST],cwd=RELEASE,check=True,stdout=subprocess.DEVNULL)
            verify_store(candidate)
            # The pending directory is private. Write the receipt before exposing the DB.
            os.replace(genesis_receipt(candidate), genesis_receipt(PREPARED))
            os.link(candidate, PREPARED)
    verify_store(PREPARED)


def activate():
    verify_store(PREPARED)
    live_receipt = genesis_receipt(LIVE)
    if LIVE.exists():
        verify_store(LIVE)
    if live_receipt.exists():
        require(live_receipt.read_bytes() == genesis_receipt(PREPARED).read_bytes(), 'conflicting live receipt')
    else:
        os.link(genesis_receipt(PREPARED),live_receipt)
    if not LIVE.exists():
        with tempfile.TemporaryDirectory(dir=LIVE.parent) as temp:
            candidate = Path(temp)/'account.sqlite'
            with sqlite3.connect(PREPARED.as_uri()+'?mode=ro',uri=True) as src, sqlite3.connect(candidate) as dst:
                src.backup(dst)
                require(dst.execute('pragma integrity_check').fetchall()==[('ok',)],'bad production copy')
            os.link(genesis_receipt(PREPARED),genesis_receipt(candidate))
            verify_store(candidate)
            os.link(candidate,LIVE)
    verify_store(LIVE)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('phase',choices=('prepare','activate'))
    phase = parser.parse_args().phase
    count = 4 if phase == 'prepare' else 5
    with (LIVE.parent/'nightly.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        evidence = review(JOBS, DAYS[:count])
        now = datetime.now(ZONE)
        require(FROM <= now < OPENING and (count == 5 or now <= DEADLINE), 'outside approved clock window')
        require(datetime.fromisoformat(evidence[-1]['accepted_at']) <= now, 'acceptance clock is in the future')
        bridge = json.loads((BUILD/'bridge-receipt.json').read_bytes())
        require(sha(Path(bridge['backup_dir'])/'original.sqlite') == bridge['before_sha256'], 'missing shadow backup')
        if phase=='prepare':
            require(not LIVE.exists(),'production already visible')
            prepare()
        else:
            prepared = json.loads((BUILD/'prepare-receipt.json').read_bytes())
            require(prepared['phase'] == 'prepare' and prepared['first_date'] == FIRST
                    and prepared['shadow'] == evidence[:4] and prepared['config_sha256'] == CONFIG
                    and prepared['genesis_sha256'] == sha(genesis_receipt(PREPARED))
                    and prepared['prepared_store_sha256'] == sha(PREPARED), 'preparation evidence changed')
            activate()
        data=dict(phase=phase,at=datetime.now(ZONE).isoformat(),shadow=evidence,first_date=FIRST,
                  account=ACCOUNT,config_sha256=CONFIG,calendar_sha256=CALENDAR,
                  prepared_store_sha256=sha(PREPARED),genesis_sha256=sha(genesis_receipt(PREPARED)))
        marker=BUILD/(phase+'-receipt.json')
        if marker.exists():
            original = json.loads(marker.read_bytes())
            require(all(original.get(k) == v for k, v in data.items() if k != 'at'), 'conflicting phase receipt')
        else:
            with tempfile.NamedTemporaryFile(mode='w', dir=BUILD) as tmp:
                json.dump(data, tmp, indent=2)
                tmp.flush()
                os.fsync(tmp.fileno())
                os.link(tmp.name, marker)
        print(json.dumps(dict(status='PASS',phase=phase,first_date=FIRST)))


if __name__ == '__main__':
    os.umask(0o077)
    sys.path.insert(0,str(RELEASE))
    try:
        main()
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps(dict(status='OPEN',reason=str(exc)),ensure_ascii=False))
        raise SystemExit(2)
