#!/usr/bin/env bash
set -euo pipefail
mkdir -p raw_sources/{lavr_psrl1,ipat_psrl2,npl_nasonov1950}
cd raw_sources
curl -fsSL --max-time 300 -O https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de422.bsp
curl -fsSL --max-time 30 -O https://eclipse.gsfc.nasa.gov/5MCSE/5MCSEcatalog.txt
curl -fsSL --max-time 30 -O https://hpiers.obspm.fr/eoppc/series/longterm/hmnao_a_2021.eop
curl -fsSL --max-time 30 "https://doi.pangaea.de/10.1594/PANGAEA.971968?format=textfile" -o evolv2k_v4.tab
curl -fsSL --max-time 30 "https://archive.org/download/chronicleofnovgo00michrich/chronicleofnovgo00michrich_djvu.txt" -o novgorod_1914_mf.txt
for i in $(seq -w 1 29); do curl -fsSL --max-time 30 "http://litopys.org.ua/lavrlet/lavr${i}.htm" -o "lavr_psrl1/lavr${i}.htm" || true; done
for i in $(seq -w 1 38); do curl -fsSL --max-time 30 "http://litopys.org.ua/ipatlet/ipat${i}.htm" -o "ipat_psrl2/ipat${i}.htm" || true; done
for i in $(seq -w 1 35); do curl -fsSL --max-time 30 "http://litopys.org.ua/novglet/novg${i}.htm" -o "npl_nasonov1950/novg${i}.htm" || true; done
echo "All public primary sources downloaded."
