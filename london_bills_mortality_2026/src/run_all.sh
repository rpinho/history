#!/bin/zsh
cd "$(dirname $0)/.."  # repo root
for m in main S1 S2 S3 S4; do
  nice -n 15 taskpolicy -c utility .venv/bin/python -I src/run_main.py $m > results/log_$m.txt 2>&1
done
echo done > results/ALL_DONE
