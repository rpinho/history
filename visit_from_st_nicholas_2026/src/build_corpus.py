#!/usr/bin/env python3
"""
Build the 100% primary 19th-century corpus for the Santa Authorship Forensics study:
  1. Disputed target: 1823 Troy Sentinel 'Account of a Visit from St. Nicholas' (56 lines)
  2. Suspect A: Clement Clarke Moore, 1844 Poems (31 verified Moore poems; excludes Visit, Bard, Hone, Mrs. Moore)
  3. Suspect B: Henry Livingston Jr., surviving manuscript poems from henrylivingston.com
  4. Impostor Controls: 1800-1835 contemporary poets from Wikisource (Halleck, Drake, Bryant, Woodworth, Sigourney)

Every raw poem is saved under data/corpus/<group>/ with exact source URL & SHA-256 hash
recorded in results/corpus_manifest.json.
"""
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path
from bs4 import BeautifulSoup
import requests

BASE = Path(__file__).resolve().parent.parent
CORPUS_DIR = BASE / "data" / "corpus"
RAW_DIR = BASE / "data" / "raw"
RESULTS_DIR = BASE / "results"

for sub in ["disputed", "moore", "livingston", "impostors"]:
    (CORPUS_DIR / sub).mkdir(parents=True, exist_ok=True)
(RAW_DIR / "livingston_html").mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "SantaAuthorshipForensics/1.0 (open-science research)"}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z']+", text))


def line_count(text: str) -> int:
    return len([l for l in text.splitlines() if l.strip()])


def clean_ws_poem(text: str) -> str:
    lines = []
    for raw in text.splitlines():
        s = re.sub(r"\s+", " ", raw.replace("\xa0", " ")).strip()
        if s:
            lines.append(s)
    return "\n".join(lines) + "\n"


def fetch_disputed_1823():
    url = "https://en.wikisource.org/wiki/Troy_Sentinel/1823/12/23/Account_of_a_Visit_from_St._Nicholas"
    r = requests.get(
        "https://en.wikisource.org/w/api.php",
        params={
            "action": "parse",
            "page": "Troy_Sentinel/1823/12/23/Account_of_a_Visit_from_St._Nicholas",
            "prop": "text",
            "format": "json",
        },
        headers=HEADERS,
        timeout=20,
    )
    r.raise_for_status()
    soup = BeautifulSoup(r.json()["parse"]["text"]["*"], "html.parser")
    poem_div = soup.find("div", class_="poem")
    assert poem_div is not None, "Could not find poem div on 1823 Troy Sentinel page"
    text = clean_ws_poem(poem_div.get_text("\n"))
    lc = line_count(text)
    assert lc == 56, f"Expected 56 lines for 1823 Troy Sentinel, got {lc}"
    assert "Dunder" in text and "Blixem" in text, "Expected original 1823 'Dunder and Blixem'"
    out_path = CORPUS_DIR / "disputed" / "visit_1823_troy_sentinel.txt"
    out_path.write_text(text, encoding="utf-8")
    return {
        "id": "visit_1823_troy_sentinel",
        "author": "disputed",
        "title": "Account of a Visit from St. Nicholas (1823 Troy Sentinel)",
        "date": "1823-12-23",
        "genre": "light_humorous_anapestic",
        "source_url": url,
        "provenance": "Troy Sentinel, Dec 23, 1823 (anonymous first printing, transcribed on Wikisource)",
        "path": str(out_path),
        "lines": lc,
        "words": word_count(text),
        "sha256": sha256_text(text),
    }


def extract_moore_1844():
    """Parse Clement Clarke Moore's 1844 Poems from Archive.org poemsmoor00moorrich."""
    src_url = "https://archive.org/stream/poemsmoor00moorrich/poemsmoor00moorrich_djvu.txt"
    raw_lines = (RAW_DIR / "moore_1844_clean.txt").read_text(encoding="utf-8", errors="replace").splitlines()

    # Exact (slug, title, start_line, end_line, genre, include)
    # Verified directly against the 1844 Table of Contents & line scan
    poems_spec = [
        ("moore_01_trip_to_saratoga", "A Trip to Saratoga", 249, 1784, "light_humorous", True),
        ("moore_02_to_my_children", "To My Children, with my Portrait", 1789, 1884, "serious_formal", True),
        ("moore_03_fashionable_countrywomen", "To the Fashionable Part of My Young Countrywomen", 1893, 2035, "light_humorous", True),
        ("moore_04_mischievous_muse", "The Mischievous Muse (Translation)", 2045, 2209, "translation", True),
        ("moore_05_fall_of_snow", "Lines Written After a Fall of Snow", 2214, 2275, "serious_formal", True),
        ("moore_06_philosophical_lectures", "To Young Ladies Who Attended Philosophical Lectures", 2281, 2401, "light_humorous", True),
        ("moore_07_name_in_sand", "On Seeing My Name Written in the Sand of the Sea-Shore", 2407, 2432, "serious_formal", True),
        ("moore_08_on_cowper", "On Cowper the Poet", 2438, 2495, "serious_formal", True),
        ("moore_09_to_petrosa", "To Petrosa", 2501, 2550, "light_humorous", True),
        ("moore_10_ode_metastasio", "Translation of Metastasio's Ode to Nice", 2555, 2718, "translation", True),
        ("moore_11_a_song", "A Song", 2723, 2768, "serious_formal", True),
        ("moore_12_old_dobbin", "Old Dobbin", 2770, 2819, "light_humorous", True),
        ("moore_13_apology_ball", "Apology for Not Accepting an Invitation to a Ball", 2828, 2959, "light_humorous", True),
        # 2960-3008: Answer by Mr. Wm. Bard (EXCLUDED - not Moore)
        ("moore_14_chorus_aeschylus", "Translation of a Chorus in Aeschylus", 3013, 3069, "translation", True),
        ("moore_15_fragment_fair", "Lines Accompanying Some Balls Sent to a Fragment Fair", 3075, 3161, "light_humorous", True),
        ("moore_16_to_a_lady", "To a Lady", 3163, 3321, "serious_formal", True),
        # 3322-3432: A Visit from St. Nicholas (EXCLUDED - disputed target)
        ("moore_17_husband_to_wife", "From a Husband to His Wife", 3434, 3568, "serious_formal", True),
        # 3569-3614: By My Late Wife (EXCLUDED - not Moore)
        ("moore_18_bunch_of_flowers", "Lines Accompanying a Bunch of Flowers", 3619, 3665, "light_humorous", True),
        # 3666-3692: Answer by Mr. P. Hone (EXCLUDED - not Moore)
        ("moore_19_yellow_fever", "Lines Written After a Season of Yellow Fever (From a Veteran Belle)", 3702, 3957, "light_humorous", True),
        ("moore_20_nymphs_mount_harmony", "To the Nymphs of Mount Harmony", 3959, 4143, "light_humorous", True),
        ("moore_21_young_lady_birthday", "To a Young Lady, on Her Birth-Day", 4145, 4208, "serious_formal", True),
        ("moore_22_paganini", "On Receiving from a Friend a Caricature Cast of Paganini", 4213, 4261, "light_humorous", True),
        ("moore_23_the_organist", "The Organist", 4267, 4393, "light_humorous", True),
        ("moore_24_pig_and_rooster", "The Pig and the Rooster", 4401, 4545, "light_humorous", True),
        ("moore_25_valentines_day", "Lines to a Young Lady for Valentine's Day", 4550, 4646, "light_humorous", True),
        ("moore_26_wine_drinker", "The Wine Drinker", 4648, 4932, "light_humorous", True),
        ("moore_27_water_drinker", "The Water Drinker", 4934, 5231, "light_humorous", True),
        ("moore_28_pair_of_gloves", "Lines Sent to a Young Lady, with a Pair of Gloves", 5236, 5278, "light_humorous", True),
        ("moore_29_farewell", "Farewell", 5284, 5351, "serious_formal", True),
        ("moore_30_sisters_of_charity", "Lines on the Sisters of Charity", 5372, 5512, "serious_formal", True),
        ("moore_31_to_my_daughter", "To My Daughter, on Her Marriage", 5517, 5638, "serious_formal", True),
        # 5639-5708: Lines to the Memory of Miss Susan Moore by my late wife (EXCLUDED - not Moore)
        ("moore_32_to_southey", "To Southey", 5715, 5920, "serious_formal", True),
    ]

    def is_header_or_junk(line: str) -> bool:
        s = line.strip()
        if not s:
            return True
        # Page numbers alone
        if re.match(r"^[\d\*\.\-\s]+$", s):
            return True
        # Running page headers like '16  A TRIP TO SARATOGA.' or 'MISCELLANEOUS POEMS.  115'
        if re.match(r"^(\d+|\*?\d+)\s+[A-Z\s\.\-\',]+$", s):
            return True
        if re.match(r"^[A-Z\s\.\-\',\*]+\s+\d+$", s):
            return True
        if re.match(r"^PART\s+(FIRST|SECOND|THIRD|THIUD|FOUR|FIVE|SIX)\.?$", s):
            return True
        if "MISCELLANEOUS" in s and "POEM" in s:
            return True
        # Pure uppercase running title headers (all caps > 80% and short)
        alpha = [c for c in s if c.isalpha()]
        if len(alpha) >= 4 and sum(c.isupper() for c in alpha) / len(alpha) > 0.88:
            return True
        return False

    records = []
    for slug, title, start, end, genre, include in poems_spec:
        if not include:
            continue
        chunk = raw_lines[start:end]
        cleaned = []
        for ln in chunk:
            if is_header_or_junk(ln):
                continue
            # Clean OCR multi-spaces
            s = re.sub(r"\s+", " ", ln).strip()
            # Drop obvious single-char OCR artifacts or footnote markers
            if len(s) <= 2:
                continue
            cleaned.append(s)
        text = "\n".join(cleaned) + "\n"
        wc = word_count(text)
        if wc < 50:
            print(f"  [WARN] Skipping short Moore poem {slug} ({wc} words)")
            continue
        out_path = CORPUS_DIR / "moore" / f"{slug}.txt"
        out_path.write_text(text, encoding="utf-8")
        records.append({
            "id": slug,
            "author": "moore",
            "title": title,
            "date": "1844 (published; composed c. 1804-1844)",
            "genre": genre,
            "source_url": src_url,
            "provenance": f"Clement C. Moore, Poems (New York: Bartlett & Welford, 1844), Archive.org poemsmoor00moorrich lines {start}-{end}",
            "path": str(out_path),
            "lines": line_count(text),
            "words": wc,
            "sha256": sha256_text(text),
        })
    return records


def curl_get(url: str) -> str:
    res = subprocess.run(
        ["curl", "-sS", "-L", "--max-time", "20", url],
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout


def extract_livingston():
    """Download verified Henry Livingston Jr. manuscript poems from henrylivingston.com."""
    # Curated list of verified Henry Livingston Jr. poems from his manuscript book & contemporary printings
    # Explicitly excludes any poems by other authors or 'A Visit from St. Nicholas'
    candidates = [
        ("beekman.htm", "Letter to my Brother Beekman", "1786", "light_humorous_anapestic"),
        ("careless.htm", "Careless Philosopher's Soliloquy", "c. 1787", "light_humorous_anapestic"),
        ("timmy.htm", "An Epistle to a Young Friend Just in Breeches (Timmy Dwight)", "1785-12-07", "light_humorous"),
        ("cathsleep.htm", "On My Little Catharine Sleeping", "1775", "family_sentimental"),
        ("easter.htm", "Easter", "1784", "religious"),
        ("job.htm", "Job", "1776", "religious"),
        ("country.htm", "Invitation to the Country", "c. 1785", "light_humorous"),
        ("tappen.htm", "Montgomery Tappan", "1784", "family_sentimental"),
        ("deathsarah.htm", "To the Memory of Sarah Welles Livingston", "1783", "family_sentimental"),
        ("joanna.htm", "Joanna's 33rd Birthday", "1787", "family_sentimental"),
        ("wren.htm", "To My Little Niece Sally Livingston (The Wren)", "c. 1785", "light_humorous"),
        ("settle.htm", "Settlement Invitation", "c. 1785", "light_humorous_anapestic"),
        ("dance.htm", "The Dance", "c. 1785", "light_humorous"),
        ("valentine.htm", "A Valentine", "c. 1785", "light_humorous"),
        ("gentleman.htm", "Gentleman Leaving Pakepsy", "c. 1786", "light_humorous_anapestic"),
        ("vine.htm", "The Vine and Oak", "c. 1786", "fable"),
        ("spadille.htm", "Spadille", "c. 1786", "light_humorous"),
        ("ca1787.htm", "Carrier Address 1787", "1787-01-01", "light_humorous_anapestic"),
        ("anne.htm", "Anne", "c. 1787", "light_humorous"),
        ("hogs.htm", "Mistress Van Kleeck (The Hogs)", "c. 1787", "light_humorous_anapestic"),
        ("montgomery.htm", "Parody on the Death of Wolfe (Montgomery)", "c. 1787", "serious_formal"),
        ("fly.htm", "The Fly", "c. 1787", "fable"),
        ("belle.htm", "Belle", "c. 1787", "light_humorous"),
        ("frontiersong.htm", "Frontier Song", "c. 1787", "light_humorous"),
        ("rispah.htm", "Rispah", "c. 1788", "religious"),
        ("procession.htm", "A Procession", "1788", "light_humorous_anapestic"),
        ("marriage.htm", "Epithalamium", "c. 1788", "serious_formal"),
        ("frogking.htm", "Frog King", "c. 1788", "fable"),
        ("bats.htm", "A Fable (Bats)", "c. 1788", "fable"),
        ("frosts.htm", "Habakkuk", "c. 1784", "religious"),
        ("isaiah.htm", "Isaiah", "c. 1784", "religious"),
        ("lofromtheeast.htm", "Lo From the East", "c. 1784", "religious"),
        ("acknow.htm", "Acknowledgment", "c. 1787", "light_humorous"),
        ("cathbreeseliv.htm", "Catharine Breese Livingston", "c. 1788", "family_sentimental"),
        ("without.htm", "Without Distinction", "c. 1790", "religious"),
    ]

    records = []
    for fname, title, date_str, genre in candidates:
        url = f"https://www.henrylivingston.com/writing/poetry/{fname}"
        try:
            html = curl_get(url)
        except Exception as e:
            print(f"  [WARN] Failed to fetch {url}: {e}")
            continue
        (RAW_DIR / "livingston_html" / fname).write_text(html, encoding="utf-8", errors="replace")
        soup = BeautifulSoup(html, "html.parser")
        # Remove sup footnote tags before text extraction
        for sup in soup.find_all("sup"):
            sup.decompose()

        # Find the primary poem table: table containing 'View in Manuscript Book' or the first main poem box
        poem_text = None
        tables = soup.find_all("table")
        for t in tables:
            txt = t.get_text("\n")
            if "View in Manuscript Book" in txt and "NAVIGATION" not in txt and len(txt) < 12000:
                poem_text = txt
                break
        if poem_text is None:
            # Fallback: largest non-navigation, non-background table with poem lines
            for t in tables[2:6]:
                txt = t.get_text("\n")
                if "NAVIGATION" not in txt and "Historical Background" not in txt and len(txt) > 250:
                    poem_text = txt
                    break
        if not poem_text:
            print(f"  [WARN] No poem table found for {fname}")
            continue

        # Clean lines: remove 'View in Manuscript Book', footnote brackets, dates/headers at top
        raw_lines = [re.sub(r"\s+", " ", l.replace("\xa0", " ")).strip() for l in poem_text.splitlines()]
        raw_lines = [l for l in raw_lines if l]
        # Strip trailing 'View in Manuscript Book' and anything after it
        cleaned = []
        for l in raw_lines:
            if "View in Manuscript Book" in l or "Published" == l or "Historical Background" in l:
                break
            if re.match(r"^\[\d+\]$", l):
                continue
            l = re.sub(r"\[\d+\]", "", l).strip()
            if l:
                cleaned.append(l)

        # Remove leading title/date lines (usually 1-3 short header lines before verse starts)
        # Heuristic: skip first line if it matches the poem title or contains 'Letter to' / '178' date header
        while cleaned and (
            cleaned[0].lower() in title.lower()
            or title.lower() in cleaned[0].lower()
            or re.search(r"\b17[789]\d\b", cleaned[0])
            or cleaned[0].startswith("who then lived")
            or cleaned[0].startswith("at New Lebanon")
            or cleaned[0].startswith("Letter sent to")
            or cleaned[0].startswith("7 ys old")
            or cleaned[0].startswith("For the ")
        ):
            cleaned.pop(0)

        text = "\n".join(cleaned) + "\n"
        wc = word_count(text)
        if wc < 70:
            print(f"  [INFO] Skipping short Livingston poem {fname} ({wc} words)")
            continue

        slug = f"liv_{fname.replace('.htm', '')}"
        out_path = CORPUS_DIR / "livingston" / f"{slug}.txt"
        out_path.write_text(text, encoding="utf-8")
        records.append({
            "id": slug,
            "author": "livingston",
            "title": title,
            "date": date_str,
            "genre": genre,
            "source_url": url,
            "provenance": f"Henry Livingston Jr. Manuscript Book transcription on henrylivingston.com ({fname})",
            "path": str(out_path),
            "lines": line_count(text),
            "words": wc,
            "sha256": sha256_text(text),
        })
        time.sleep(0.15)
    return records


def extract_impostors():
    """Download >= 15 verified 1800-1835 contemporary American/British impostor poems from Wikisource."""
    targets = [
        # Fitz-Greene Halleck (New York Knickerbocker poet, 1790-1867)
        ("halleck_marco_bozzaris", "Fitz-Greene Halleck", "Marco Bozzaris", "1825", "Marco_Bozzaris"),
        ("halleck_alnwick_castle", "Fitz-Greene Halleck", "Alnwick Castle", "1822", "Alnwick_Castle_(Halleck)"),
        ("halleck_burns", "Fitz-Greene Halleck", "Burns", "1822", "Burns_(Halleck)"),
        ("halleck_on_death_of_drake", "Fitz-Greene Halleck", "On the Death of Joseph Rodman Drake", "1820", "On_the_Death_of_Joseph_Rodman_Drake"),
        # Joseph Rodman Drake (New York Knickerbocker poet, 1795-1820)
        ("drake_american_flag", "Joseph Rodman Drake", "The American Flag", "1819", "The_American_Flag_(Drake)"),
        ("drake_bronx", "Joseph Rodman Drake", "Bronx", "1818", "Bronx"),
        # William Cullen Bryant (New York poet, 1794-1878)
        ("bryant_thanatopsis", "William Cullen Bryant", "Thanatopsis", "1817", "Thanatopsis"),
        ("bryant_waterfowl", "William Cullen Bryant", "To a Waterfowl", "1818", "To_a_Waterfowl"),
        ("bryant_green_river", "William Cullen Bryant", "Green River", "1821", "Green_River_(Bryant)"),
        ("bryant_yellow_violet", "William Cullen Bryant", "The Yellow Violet", "1814", "The_Yellow_Violet"),
        ("bryant_forest_hymn", "William Cullen Bryant", "A Forest Hymn", "1825", "A_Forest_Hymn"),
        # Samuel Woodworth (New York poet, 1784-1842)
        ("woodworth_old_oaken_bucket", "Samuel Woodworth", "The Old Oaken Bucket", "1817", "The_Old_Oaken_Bucket"),
        ("woodworth_hunters_kentucky", "Samuel Woodworth", "The Hunters of Kentucky", "1821", "Hunters_of_Kentucky"),
        # Lydia Huntley Sigourney (Connecticut poet, 1791-1865)
        ("sigourney_indian_names", "Lydia Huntley Sigourney", "Indian Names", "1834", "Indian_Names"),
        ("sigourney_niagara", "Lydia Huntley Sigourney", "Niagara", "1834", "Niagara_(Sigourney)"),
        # Thomas Moore (1779-1852, massively popular light/anapestic poet in NY 1800-1830)
        ("tmoore_minstrel_boy", "Thomas Moore", "The Minstrel Boy", "1813", "The_Minstrel_Boy"),
        ("tmoore_last_rose", "Thomas Moore", "The Last Rose of Summer", "1813", "The_Last_Rose_of_Summer"),
        ("tmoore_believe_me", "Thomas Moore", "Believe Me, If All Those Endearing Young Charms", "1808", "Believe_me,_if_all_those_endearing_young_charms"),
        # Lord Byron / Sir Walter Scott / Robert Southey (1800-1830 British light & narrative verse widely read in NY)
        ("byron_sennacherib", "Lord Byron", "The Destruction of Sennacherib (anapestic)", "1815", "The_Destruction_of_Sennacherib"),
        ("southey_blenheim", "Robert Southey", "After Blenheim", "1798", "After_Blenheim"),
        ("southey_inchcape", "Robert Southey", "The Inchcape Rock", "1802", "The_Inchcape_Rock"),
    ]

    records = []
    for slug, poet, title, date_str, ws_page in targets:
        r = requests.get(
            "https://en.wikisource.org/w/api.php",
            params={"action": "parse", "page": ws_page, "prop": "text", "format": "json"},
            headers=HEADERS,
            timeout=20,
        )
        if not r.ok or "parse" not in r.json():
            print(f"  [WARN] Wikisource page not found: {ws_page}")
            continue
        soup = BeautifulSoup(r.json()["parse"]["text"]["*"], "html.parser")
        poem_divs = soup.find_all("div", class_="poem")
        if not poem_divs:
            print(f"  [WARN] No div.poem in {ws_page}")
            continue
        text = clean_ws_poem("\n".join(d.get_text("\n") for d in poem_divs))
        wc = word_count(text)
        if wc < 70:
            print(f"  [INFO] Skipping short impostor {ws_page} ({wc} words)")
            continue
        out_path = CORPUS_DIR / "impostors" / f"{slug}.txt"
        out_path.write_text(text, encoding="utf-8")
        records.append({
            "id": slug,
            "author": f"impostor:{poet}",
            "impostor_poet": poet,
            "title": title,
            "date": date_str,
            "genre": "contemporary_impostor",
            "source_url": f"https://en.wikisource.org/wiki/{ws_page}",
            "provenance": f"Wikisource primary text for {poet} ({date_str})",
            "path": str(out_path),
            "lines": line_count(text),
            "words": wc,
            "sha256": sha256_text(text),
        })
        time.sleep(0.1)
    return records


def main():
    print("1. Fetching 1823 Troy Sentinel disputed text...")
    disputed = fetch_disputed_1823()
    print(f"   OK: {disputed['lines']} lines, {disputed['words']} words")

    print("2. Extracting Clement Clarke Moore (1844 Poems, excluding Visit/Bard/Hone/Mrs. Moore)...")
    moore = extract_moore_1844()
    print(f"   OK: {len(moore)} Moore poems, total words = {sum(x['words'] for x in moore)}")

    print("3. Fetching Henry Livingston Jr. manuscript poems...")
    livingston = extract_livingston()
    print(f"   OK: {len(livingston)} Livingston poems, total words = {sum(x['words'] for x in livingston)}")

    print("4. Fetching 1800-1835 contemporary impostor poems...")
    impostors = extract_impostors()
    print(f"   OK: {len(impostors)} Impostor poems, total words = {sum(x['words'] for x in impostors)}")

    manifest = {
        "study": "Santa Authorship Forensics (1823 Visit from St. Nicholas: Moore vs Livingston)",
        "counts": {
            "disputed": 1,
            "moore": len(moore),
            "livingston": len(livingston),
            "impostors": len(impostors),
            "total_known_suspect_poems": len(moore) + len(livingston),
        },
        "total_words": {
            "disputed": disputed["words"],
            "moore": sum(x["words"] for x in moore),
            "livingston": sum(x["words"] for x in livingston),
            "impostors": sum(x["words"] for x in impostors),
        },
        "exclusions_documented": [
            "A Visit from St. Nicholas (excluded from Moore 1844 — disputed target)",
            "Answer to the Preceding, by Mr. Wm. Bard (excluded from Moore 1844 — non-Moore author)",
            "Lines by My Late Wife, written in an Album (excluded from Moore 1844 — non-Moore author)",
            "Answer to the Preceding, by Mr. P. Hone (excluded from Moore 1844 — non-Moore author)",
            "Lines to the Memory of Miss Susan Moore, by my late wife (excluded from Moore 1844 — non-Moore author)",
        ],
        "disputed": disputed,
        "moore": moore,
        "livingston": livingston,
        "impostors": impostors,
    }
    manifest_path = RESULTS_DIR / "corpus_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nSaved manifest to {manifest_path}")


if __name__ == "__main__":
    main()
