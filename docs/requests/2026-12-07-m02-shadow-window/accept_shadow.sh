#!/bin/bash
# Debian cron, Shanghai 23:55 on the two approved dates.
set -eu
umask 077
ulimit -v 2000000
export TZ=Asia/Shanghai OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
batch=$(cd "$(dirname "$0")" && pwd)
jobs=/home/elfbob/jobs
root="$jobs/m02-futures-v2"
accept="$jobs/m02-acceptance"
day=$(date +%F)
case "$day" in
  2026-12-07|2026-12-08) ;;
  *) exit 2 ;;
esac
[[ $(date +%H%M) < 2355 ]] && exit 2
exec 9>"$batch/independent.lock"
flock -n 9 || exit 2
exec >>"$batch/independent-$day.log" 2>&1
result="$accept/futures-v2-shadow-$day.json"
temp=$(mktemp -d "$batch/.accept-$day.XXXXXX")
trap 'rm -rf -- "$temp"' EXIT
accept_rc=0
if [[ ! -e "$result" ]]; then
  /home/elfbob/claude-code/stock_selector/.venv/bin/python -B "$accept/m02_acceptance_nightly.py" \
    futures-v2 --store "$root/state-shadow/account.sqlite" --account m02-futures-observation-v2-shadow \
    --targets-root "$root/targets" --date "$day" --out "$temp/independent.json" || accept_rc=$?
  if [[ -s "$temp/independent.json" ]]; then
    ln "$temp/independent.json" "$result"
  else
    accept_rc=2
  fi
fi
review_rc=0
count=4
[[ "$day" == 2026-12-08 ]] && count=5
/usr/bin/python3 -B "$batch/review_shadow.py" "$count" > "$temp/window.json" || review_rc=$?
if [[ -s "$temp/window.json" && ( "$review_rc" == 0 || "$review_rc" == 2 ) ]]; then
  mv "$temp/window.json" "$batch/window-$day.json"
fi
[[ "$accept_rc" == 0 && "$review_rc" == 0 ]]
