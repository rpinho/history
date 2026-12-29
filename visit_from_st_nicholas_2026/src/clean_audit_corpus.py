#!/usr/bin/env python3
"""
Audit and clean every Livingston & Moore poem based on Blue/Red referee findings:
  1. Trim liv_frogking.txt to remove modern commentary & Androboros excerpt.
  2. Drop liv_cathbreeseliv.txt (mostly biography/gravestone note around 4 lines).
  3. Audit all remaining Livingston files for modern commentary markers ('Historical', 'Published', 'Clinton', 'Jackson', 'gravestone', 'biography', 'Source', 'manuscript').
  4. Fix wrapped line in moore_24_pig_and_rooster.txt ('drinking.') and strip prose footnote in moore_03.
  5. Update results/corpus_manifest.json with fresh word/line counts and SHA-256 hashes.
"""
import hashlib
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
CORPUS_DIR = BASE / "data" / "corpus"
MANIFEST_PATH = BASE / "results" / "corpus_manifest.json"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z']+", text))


def line_count(text: str) -> int:
    return len([l for l in text.splitlines() if l.strip()])


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    # 1. Inspect & clean liv_frogking.txt
    fk_path = CORPUS_DIR / "livingston" / "liv_frogking.txt"
    if fk_path.exists():
        fk_lines = fk_path.read_text(encoding="utf-8").splitlines()
        # Keep only lines before commentary ('Original Source' / 'DeWitt Clinton' / 'Historical' / 'Fable' prose)
        clean_fk = []
        for ln in fk_lines:
            if any(k in ln for k in ["Original Source", "DeWitt Clinton", "Andrew Jackson", "Androboros", "Historical", "Governor"]):
                break
            clean_fk.append(ln)
        # Also trim trailing blank/short prose lines after the fable ends
        while clean_fk and len(clean_fk[-1].split()) > 16:
            clean_fk.pop()
        fk_path.write_text("\n".join(clean_fk) + "\n", encoding="utf-8")
        print(f"Cleaned liv_frogking.txt: {len(fk_lines)} -> {len(clean_fk)} lines ({word_count(fk_path.read_text())} words)")

    # 2. Remove liv_cathbreeseliv.txt
    cb_path = CORPUS_DIR / "livingston" / "liv_cathbreeseliv.txt"
    if cb_path.exists():
        cb_path.unlink()
        print("Removed liv_cathbreeseliv.txt (mostly biography/gravestone prose)")

    # 3. Audit all Livingston poems for any remaining prose/commentary lines (> 18 words per line or editorial keywords)
    new_liv = []
    for rec in manifest["livingston"]:
        if rec["id"] == "liv_cathbreeseliv":
            continue
        p = Path(rec["path"])
        if not p.exists():
            continue
        lines = p.read_text(encoding="utf-8").splitlines()
        cleaned = []
        dropped = 0
        for ln in lines:
            if any(k in ln for k in ["Manuscript Book", "Historical Background", "Original Source", "Published in", "Poughkeepsie Journal", "gravestone", "buried in"]):
                dropped += 1
                break
            # Drop obvious multi-sentence editorial prose lines (> 22 words)
            if len(ln.split()) > 22:
                dropped += 1
                continue
            cleaned.append(ln)
        text = "\n".join(cleaned) + "\n"
        wc = word_count(text)
        if wc < 60:
            print(f"  Dropping {rec['id']} after cleanup ({wc} words < 60)")
            p.unlink(missing_ok=True)
            continue
        if dropped:
            print(f"  Trimmed {dropped} prose/editorial lines from {rec['id']} (now {len(cleaned)} lines, {wc} words)")
        p.write_text(text, encoding="utf-8")
        rec["lines"] = line_count(text)
        rec["words"] = wc
        rec["sha256"] = sha256_text(text)
        new_liv.append(rec)
    manifest["livingston"] = new_liv

    # 4. Fix wrapped line in moore_24_pig_and_rooster.txt and prose footnote in moore_03
    pig_path = CORPUS_DIR / "moore" / "moore_24_pig_and_rooster.txt"
    if pig_path.exists():
        lines = pig_path.read_text(encoding="utf-8").splitlines()
        fixed = []
        for ln in lines:
            if ln.strip() == "drinking." and fixed:
                fixed[-1] = fixed[-1] + " drinking."
            else:
                fixed.append(ln)
        pig_path.write_text("\n".join(fixed) + "\n", encoding="utf-8")
        print(f"Fixed wrapped line in moore_24_pig_and_rooster.txt ({len(lines)} -> {len(fixed)} lines)")

    m3_path = CORPUS_DIR / "moore" / "moore_03_fashionable_countrywomen.txt"
    if m3_path.exists():
        lines = m3_path.read_text(encoding="utf-8").splitlines()
        # Drop any footnote lines starting with '*' or short prose note at end
        fixed = [ln for ln in lines if not ln.strip().startswith("*")]
        m3_path.write_text("\n".join(fixed) + "\n", encoding="utf-8")

    # Refresh Moore stats & hashes
    for rec in manifest["moore"]:
        p = Path(rec["path"])
        text = p.read_text(encoding="utf-8")
        rec["lines"] = line_count(text)
        rec["words"] = word_count(text)
        rec["sha256"] = sha256_text(text)

    # Update manifest totals and exclusions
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
    manifest["exclusions_documented"].extend([
        "moore_07_name_in_sand (45 words, excluded by >=50-word length cutoff)",
        "liv_cathbreeseliv (dropped after Red Team audit: mostly biography/gravestone prose around 4-line epigram)",
        "liv_frogking editorial commentary & Androboros excerpt trimmed after Red Team audit",
    ])
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("\nUPDATED CLEAN CORPUS SUMMARY:")
    print(json.dumps({"counts": manifest["counts"], "total_words": manifest["total_words"]}, indent=2))


if __name__ == "__main__":
    main()
