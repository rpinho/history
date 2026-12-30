#!/bin/zsh
# Download UKDS SN 854104 (public, no login) and the chnm/bom Laxton file used only for cross-check C6.
set -e
cd "$(dirname $0)/.."
mkdir -p data/raw/ukds data/raw/chnm
curl -sL -o data/raw/ukds/WeeklyBillsMortality1644to1849.zip https://reshare.ukdataservice.ac.uk/854104/1/WeeklyBillsMortality1644to1849.zip
echo "05642784815756ffc9800fef5edb7e71  data/raw/ukds/WeeklyBillsMortality1644to1849.zip" | md5sum -c 2>/dev/null || \
  [ "$(md5 -q data/raw/ukds/WeeklyBillsMortality1644to1849.zip)" = 05642784815756ffc9800fef5edb7e71 ]
unzip -oq data/raw/ukds/WeeklyBillsMortality1644to1849.zip -d data/raw/ukds/x
curl -sfL -o data/raw/chnm/2025-07-23-Laxton-weeklybills-causes.csv \
  https://raw.githubusercontent.com/chnm/bom/69c7396461ccdc4998572547f1305b4b34bf533c/bom-data/data-csvs/2025-07-23-Laxton-weeklybills-causes.csv
shasum -a 256 -c freeze/chnm_laxton.sha256
echo ok
