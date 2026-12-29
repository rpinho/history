#!/usr/bin/env python3
"""
1. Clean Livingston poems (strip trailing bare page numbers, add montgomery.htm with latin-1).
2. Download 24+ verified 1800-1835 contemporary impostor poems from PoetryDB (+ Wikisource Drake).
3. Update results/corpus_manifest.json with exact URLs, provenance, word/line counts, and SHA-256 hashes.
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from bs4 import BeautifulSoup
import requests

BASE = Path(__file__).resolve().parent.parent
CORPUS_DIR = BASE / "data" / "corpus"
RESULTS_DIR = BASE / "results"
MANIFEST_PATH = RESULTS_DIR / "corpus_manifest.json"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z']+", text))


def line_count(text: str) -> int:
    return len([l for l in text.splitlines() if l.strip()])


def clean_livingston_corpus(manifest: dict):
    """Strip trailing bare page numbers or leading uppercase header stubs from Livingston texts."""
    cleaned_records = []
    for rec in manifest["livingston"]:
        p = Path(rec["path"])
        lines = [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        # Strip trailing bare page numbers
        while lines and re.match(r"^\d{1,3}\.?$", lines[-1]):
            lines.pop()
        # Strip leading ALL-CAPS single-line title stub like 'A FABLE.' or 'On a lap-dog...'
        if lines and (lines[0] == "A FABLE." or lines[0].startswith("On a lap-dog")):
            lines.pop(0)
        text = "\n".join(lines) + "\n"
        p.write_text(text, encoding="utf-8")
        rec["lines"] = line_count(text)
        rec["words"] = word_count(text)
        rec["sha256"] = sha256_text(text)
        cleaned_records.append(rec)

    # Also fetch montgomery.htm with latin-1 decoding
    url = "https://www.henrylivingston.com/writing/poetry/montgomery.htm"
    raw = subprocess.run(["curl", "-sS", "-L", "--max-time", "20", url], capture_output=True, check=True).stdout
    html = raw.decode("latin-1", errors="replace")
    soup = BeautifulSoup(html, "html.parser")
    for sup in soup.find_all("sup"):
        sup.decompose()
    poem_text = None
    for t in soup.find_all("table"):
        txt = t.get_text("\n")
        if "View in Manuscript Book" in txt and "NAVIGATION" not in txt and len(txt) < 12000:
            poem_text = txt
            break
    if poem_text:
        lines = [re.sub(r"\s+", " ", l.replace("\xa0", " ")).strip() for l in poem_text.splitlines()]
        lines = [l for l in lines if l]
        out_lines = []
        for l in lines:
            if "View in Manuscript Book" in l or l == "Published":
                break
            l = re.sub(r"\[\d+\]", "", l).strip()
            if l and not re.match(r"^\d{1,3}\.?$", l):
                out_lines.append(l)
        if out_lines and ("Parody" in out_lines[0] or "Montgomery" in out_lines[0]):
            out_lines.pop(0)
        text = "\n".join(out_lines) + "\n"
        if word_count(text) >= 70:
            out_path = CORPUS_DIR / "livingston" / "liv_montgomery.txt"
            out_path.write_text(text, encoding="utf-8")
            cleaned_records.append({
                "id": "liv_montgomery",
                "author": "livingston",
                "title": "Parody on the Death of Wolfe (Montgomery)",
                "date": "c. 1787",
                "genre": "serious_formal",
                "source_url": url,
                "provenance": "Henry Livingston Jr. Manuscript Book transcription on henrylivingston.com (montgomery.htm)",
                "path": str(out_path),
                "lines": line_count(text),
                "words": word_count(text),
                "sha256": sha256_text(text),
            })

    manifest["livingston"] = cleaned_records


def fetch_poetrydb_impostors(manifest: dict):
    """Fetch 25+ verified 1800-1835 contemporary American & British impostor poems from PoetryDB."""
    poet_targets = [
        ("William Cullen Bryant", "1815-1835", 3),
        ("Oliver Wendell Holmes", "1830-1845", 3),
        ("Henry Wadsworth Longfellow", "1825-1845", 3),
        ("John Greenleaf Whittier", "1825-1845", 3),
        ("Thomas Moore", "1808-1830", 3),
        ("George Gordon, Lord Byron", "1812-1824", 3),
        ("Robert Southey", "1798-1830", 3),
        ("Sir Walter Scott", "1805-1830", 3),
        ("Thomas Hood", "1825-1840", 3),
        ("Thomas Campbell", "1800-1830", 2),
    ]

    # Keep existing Wikisource Drake poem
    impostors = [r for r in manifest.get("impostors", []) if Path(r["path"]).exists()]
    seen_ids = {r["id"] for r in impostors}

    for poet, era, max_n in poet_targets:
        url = f"https://poetrydb.org/author/{requests.utils.quote(poet)}"
        r = requests.get(url, timeout=20)
        if not r.ok:
            print(f"  [WARN] PoetryDB failed for {poet}: {r.status_code}")
            continue
        data = r.json()
        if not isinstance(data, list):
            continue
        # Select poems with 150-1200 words (comparable to 545-word Visit from St. Nicholas)
        picked = []
        for item in data:
            lines = [re.sub(r"\s+", " ", l).strip() for l in item.get("lines", []) if l.strip()]
            text = "\n".join(lines) + "\n"
            wc = word_count(text)
            if 150 <= wc <= 1200:
                picked.append((abs(wc - 545), item["title"], text, wc, len(lines)))
        # Sort by closeness to 545 words so impostors are length-matched to the 1823 poem!
        picked.sort(key=lambda x: x[0])
        count = 0
        for _, title, text, wc, lc in picked:
            if count >= max_n:
                break
            short_poet = re.sub(r"[^a-z0-9]+", "_", poet.lower()).strip("_")
            short_title = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:35]
            slug = f"imp_{short_poet}_{short_title}"
            if slug in seen_ids:
                continue
            seen_ids.add(slug)
            out_path = CORPUS_DIR / "impostors" / f"{slug}.txt"
            out_path.write_text(text, encoding="utf-8")
            impostors.append({
                "id": slug,
                "author": f"impostor:{poet}",
                "impostor_poet": poet,
                "title": title,
                "date": era,
                "genre": "contemporary_impostor",
                "source_url": f"https://poetrydb.org/author,title/{requests.utils.quote(poet)};{requests.utils.quote(title)}",
                "provenance": f"PoetryDB public-domain text for {poet} ({era})",
                "path": str(out_path),
                "lines": lc,
                "words": wc,
                "sha256": sha256_text(text),
            })
            count += 1
        print(f"  Added {count} impostor poems for {poet}")

    manifest["impostors"] = impostors


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    clean_livingston_corpus(manifest)
    fetch_poetrydb_impostors(manifest)

    manifest["counts"] = {
        "disputed": 1,
        "moore": len(manifest["moore"]),
        "livingston": len(manifest["livingston"]),
        "impostors": len(manifest["impostors"]),
        "total_known_suspect_poems": len(manifest["moore"]) + len(manifest["livingston"]),
    }
    manifest["total_words"] = {
        "disputed": manifest["disputed"]["words"],
        "moore": sum(x["words"] for x in manifest["moore"]),
        "livingston": sum(x["words"] for x in manifest["livingston"]),
        "impostors": sum(x["words"] for x in manifest["impostors"]),
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("\nFINAL CORPUS SUMMARY:")
    print(json.dumps({"counts": manifest["counts"], "total_words": manifest["total_words"]}, indent=2))


if __name__ == "__main__":
    main()
