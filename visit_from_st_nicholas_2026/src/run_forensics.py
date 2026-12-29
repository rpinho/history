#!/usr/bin/env python3
"""
Santa Authorship Forensics (1823 'A Visit from St. Nicholas': Clement Clarke Moore vs. Henry Livingston Jr.)
6 Independent Forensic Families with Strict Leave-One-Poem-Out CV (Zero Data Leakage):
  1. Burrows' Delta & Würzburg Cosine Delta (MFW 100-500)
  2. Character 3-5-gram TF-IDF Linear SVM & Calibrated Logistic Regression
  3. Mosteller-Wallace Function-Word Bayesian Naive Bayes & Per-Word Log-Odds Ratio
  4. Phonetic & Prosodic Meter Fingerprint (CMU Pronouncing Dictionary: anapest/iamb/AABB/ARPAbet)
  5. Koppel & Winter General Impostors (GI) Method (1,000 bootstrap feature-subspace trials vs 26 contemporary impostors)
  6. 5,000-Permutation Null Test + Genre/Meter/Length Confounder Audit (Steelmanning Moore)

All decisive numbers, confusion matrices, per-poem predictions, and confounder audits are saved
permanently to results/forensics_results.json.
"""
import json
import math
import re
import warnings
from collections import Counter
from pathlib import Path

warnings.filterwarnings("ignore", category=FutureWarning)

import numpy as np
import pronouncing
from scipy.spatial.distance import cosine
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

BASE = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE / "results"
MANIFEST_PATH = RESULTS_DIR / "corpus_manifest.json"

RNG = np.random.default_rng(20261224)

# Standard topic-free English function words (Mosteller-Wallace style closed-class lexicon)
FUNCTION_WORDS = sorted(set([
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but",
    "by", "can", "could", "did", "do", "does", "done", "down", "during", "each", "either", "ere",
    "even", "ever", "every", "for", "from", "had", "has", "have", "he", "her", "here", "hers",
    "him", "his", "how", "i", "if", "in", "into", "is", "it", "its", "just", "like", "may", "me",
    "might", "more", "most", "much", "must", "my", "near", "neither", "never", "no", "nor", "not",
    "now", "of", "off", "oft", "often", "on", "once", "one", "only", "or", "other", "our", "out",
    "over", "own", "round", "same", "shall", "she", "should", "since", "so", "some", "still",
    "such", "than", "that", "the", "thee", "their", "them", "then", "there", "these", "they",
    "thine", "this", "tho", "those", "thou", "though", "through", "thy", "till", "to", "too",
    "under", "until", "unto", "up", "upon", "us", "very", "was", "we", "well", "were", "what",
    "when", "where", "which", "while", "who", "whom", "whose", "why", "will", "with", "within",
    "without", "would", "ye", "yet", "you", "your",
]))


def normalize_text(text: str, expand_ampersand: bool = True) -> str:
    """Uniform archival normalization so manuscript '&' or OCR punctuation spaces never leak source."""
    s = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2014", " - ").replace("\u2013", " - ")
    if expand_ampersand:
        s = re.sub(r"\s*&\s*", " and ", s)
    s = re.sub(r"[ \t]+", " ", s)
    # Remove OCR spaces before punctuation uniformly across all sources (Blue Team audit fix)
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    return s


def tokenize_words(text: str) -> list[str]:
    s = normalize_text(text).lower()
    # Keep contractions intact except leading/trailing apostrophes
    toks = re.findall(r"[a-z]+(?:'[a-z]+)?", s)
    # Map archaic elisions uniformly
    elision_map = {
        "thro": "through", "thro'": "through", "tho": "though", "tho'": "though",
        "o'er": "over", "e'er": "ever", "ne'er": "never", "'twas": "twas",
        "twas": "twas", "'tis": "tis", "tis": "tis",
    }
    return [elision_map.get(t, t) for t in toks]


def truncate_to_words(text: str, max_words: int = 545) -> str:
    """Truncate poem to first max_words words for length-matched control."""
    lines_out = []
    wc = 0
    for ln in text.splitlines():
        w = re.findall(r"[A-Za-z']+", ln)
        if wc + len(w) > max_words and lines_out:
            break
        lines_out.append(ln)
        wc += len(w)
    return "\n".join(lines_out)


def load_corpus():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    def load_rec(rec):
        raw = Path(rec["path"]).read_text(encoding="utf-8")
        norm = normalize_text(raw)
        toks = tokenize_words(raw)
        return {**rec, "raw_text": raw, "norm_text": norm, "tokens": toks}

    disputed = load_rec(manifest["disputed"])
    moore = [load_rec(r) for r in manifest["moore"]]
    livingston = [load_rec(r) for r in manifest["livingston"]]
    impostors = [load_rec(r) for r in manifest["impostors"]]
    return disputed, moore, livingston, impostors


# ---------------------------------------------------------------------------
# METHOD 1: Burrows' Delta & Würzburg Cosine Delta (MFW 100, 200, 300, 500)
# ---------------------------------------------------------------------------
def build_mfw_vocab(docs, k):
    c = Counter()
    for d in docs:
        c.update(d["tokens"])
    return [w for w, _ in c.most_common(k)]


def doc_rel_freq(tokens, vocab):
    n = max(len(tokens), 1)
    c = Counter(tokens)
    return np.array([c[w] / n for w in vocab], dtype=float)


def method1_deltas(disputed, moore, livingston):
    """Strict LOPO-CV Burrows' Manhattan Delta & Würzburg Cosine Delta."""
    known = moore + livingston
    y = np.array([0] * len(moore) + [1] * len(livingston))  # 0=Moore, 1=Livingston
    results = {}

    for mfw in [100, 200, 300, 500]:
        burrows_scores = np.zeros(len(known))
        cosine_scores = np.zeros(len(known))

        for i in range(len(known)):
            train_docs = [known[j] for j in range(len(known)) if j != i]
            train_y = np.delete(y, i)
            vocab = build_mfw_vocab(train_docs, mfw)
            X_tr = np.vstack([doc_rel_freq(d["tokens"], vocab) for d in train_docs])
            mu = X_tr.mean(axis=0)
            sd = X_tr.std(axis=0)
            sd[sd == 0] = 1.0
            Z_tr = (X_tr - mu) / sd

            # Author centroids in z-space
            c_moore = Z_tr[train_y == 0].mean(axis=0)
            c_liv = Z_tr[train_y == 1].mean(axis=0)

            z_test = (doc_rel_freq(known[i]["tokens"], vocab) - mu) / sd
            # Positive margin = closer to Livingston than Moore
            d_b_m = np.mean(np.abs(z_test - c_moore))
            d_b_l = np.mean(np.abs(z_test - c_liv))
            burrows_scores[i] = d_b_m - d_b_l

            d_c_m = cosine(z_test, c_moore)
            d_c_l = cosine(z_test, c_liv)
            cosine_scores[i] = d_c_m - d_c_l

        # Full fit on all 64 known poems to score disputed 1823
        vocab_full = build_mfw_vocab(known, mfw)
        X_all = np.vstack([doc_rel_freq(d["tokens"], vocab_full) for d in known])
        mu = X_all.mean(axis=0)
        sd = X_all.std(axis=0)
        sd[sd == 0] = 1.0
        Z_all = (X_all - mu) / sd
        c_moore = Z_all[y == 0].mean(axis=0)
        c_liv = Z_all[y == 1].mean(axis=0)
        z_disp = (doc_rel_freq(disputed["tokens"], vocab_full) - mu) / sd

        b_m = float(np.mean(np.abs(z_disp - c_moore)))
        b_l = float(np.mean(np.abs(z_disp - c_liv)))
        c_m = float(cosine(z_disp, c_moore))
        c_l = float(cosine(z_disp, c_liv))

        # Also pooled-author-profile cosine delta (concatenated Moore vs concatenated Livingston)
        tok_m = [t for d in moore for t in d["tokens"]]
        tok_l = [t for d in livingston for t in d["tokens"]]
        z_pm = (doc_rel_freq(tok_m, vocab_full) - mu) / sd
        z_pl = (doc_rel_freq(tok_l, vocab_full) - mu) / sd
        c_pm = float(cosine(z_disp, z_pm))
        c_pl = float(cosine(z_disp, z_pl))

        results[f"mfw_{mfw}"] = {
            "burrows_lopo_acc": float(accuracy_score(y, (burrows_scores > 0).astype(int))),
            "burrows_lopo_auc": float(roc_auc_score(y, burrows_scores)),
            "burrows_cm": confusion_matrix(y, (burrows_scores > 0).astype(int)).tolist(),
            "cosine_lopo_acc": float(accuracy_score(y, (cosine_scores > 0).astype(int))),
            "cosine_lopo_auc": float(roc_auc_score(y, cosine_scores)),
            "cosine_cm": confusion_matrix(y, (cosine_scores > 0).astype(int)).tolist(),
            "disputed_burrows_moore": round(b_m, 4),
            "disputed_burrows_livingston": round(b_l, 4),
            "disputed_burrows_winner": "livingston" if b_l < b_m else "moore",
            "disputed_cosine_moore": round(c_m, 4),
            "disputed_cosine_livingston": round(c_l, 4),
            "disputed_cosine_margin_liv_adv": round(c_m - c_l, 4),
            "disputed_cosine_winner": "livingston" if c_l < c_m else "moore",
            "disputed_pooled_cosine_moore": round(c_pm, 4),
            "disputed_pooled_cosine_livingston": round(c_pl, 4),
            "disputed_pooled_cosine_winner": "livingston" if c_pl < c_pm else "moore",
        }
    return results


# ---------------------------------------------------------------------------
# METHOD 2: Character 3-5-gram TF-IDF Linear SVM & Calibrated Logistic Regression
# ---------------------------------------------------------------------------
def method2_char_ngrams(disputed, moore, livingston):
    known = moore + livingston
    y = np.array([0] * len(moore) + [1] * len(livingston))
    texts = [d["norm_text"].lower() for d in known]
    disp_text = disputed["norm_text"].lower()

    svm_dec = np.zeros(len(known))
    svm_prob = np.zeros(len(known))
    lr_prob = np.zeros(len(known))

    for i in range(len(known)):
        tr_texts = [texts[j] for j in range(len(known)) if j != i]
        tr_y = np.delete(y, i)
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2, max_features=15000)
        X_tr = vec.fit_transform(tr_texts)
        X_te = vec.transform([texts[i]])

        svm = LinearSVC(C=1.0, class_weight="balanced", random_state=42)
        svm.fit(X_tr, tr_y)
        svm_dec[i] = svm.decision_function(X_te)[0]

        cal_svm = CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced", random_state=42), cv=5)
        cal_svm.fit(X_tr, tr_y)
        svm_prob[i] = cal_svm.predict_proba(X_te)[0, 1]

        lr = LogisticRegression(C=2.0, class_weight="balanced", max_iter=1000)
        lr.fit(X_tr, tr_y)
        lr_prob[i] = lr.predict_proba(X_te)[0, 1]

    # Fit on all 64 known poems -> score disputed 1823
    vec_full = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2, max_features=15000)
    X_all = vec_full.fit_transform(texts)
    X_disp = vec_full.transform([disp_text])

    svm_full = LinearSVC(C=1.0, class_weight="balanced", random_state=42).fit(X_all, y)
    cal_full = CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced", random_state=42), cv=5).fit(X_all, y)
    lr_full = LogisticRegression(C=2.0, class_weight="balanced", max_iter=1000).fit(X_all, y)

    # Also length-truncated (545 words) sensitivity check
    trunc_texts = [truncate_to_words(d["norm_text"], 545).lower() for d in known]
    vec_tr = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2, max_features=15000)
    X_tr_all = vec_tr.fit_transform(trunc_texts)
    X_tr_disp = vec_tr.transform([disp_text])
    cal_tr = CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced", random_state=42), cv=5).fit(X_tr_all, y)
    lr_tr = LogisticRegression(C=2.0, class_weight="balanced", max_iter=1000).fit(X_tr_all, y)

    return {
        "svm_lopo_acc": float(accuracy_score(y, (svm_dec > 0).astype(int))),
        "svm_lopo_auc": float(roc_auc_score(y, svm_dec)),
        "svm_cm": confusion_matrix(y, (svm_dec > 0).astype(int)).tolist(),
        "lr_lopo_acc": float(accuracy_score(y, (lr_prob > 0.5).astype(int))),
        "lr_lopo_auc": float(roc_auc_score(y, lr_prob)),
        "lr_cm": confusion_matrix(y, (lr_prob > 0.5).astype(int)).tolist(),
        "disputed_svm_decision": round(float(svm_full.decision_function(X_disp)[0]), 4),
        "disputed_svm_prob_livingston": round(float(cal_full.predict_proba(X_disp)[0, 1]), 4),
        "disputed_lr_prob_livingston": round(float(lr_full.predict_proba(X_disp)[0, 1]), 4),
        "disputed_winner": "livingston" if float(cal_full.predict_proba(X_disp)[0, 1]) > 0.5 else "moore",
        "length_matched_545w_svm_prob_livingston": round(float(cal_tr.predict_proba(X_tr_disp)[0, 1]), 4),
        "length_matched_545w_lr_prob_livingston": round(float(lr_tr.predict_proba(X_tr_disp)[0, 1]), 4),
    }


# ---------------------------------------------------------------------------
# METHOD 3: Mosteller-Wallace Function-Word Bayesian Naive Bayes & Log-Odds
# ---------------------------------------------------------------------------
def method3_mosteller_wallace(disputed, moore, livingston):
    known = moore + livingston
    y = np.array([0] * len(moore) + [1] * len(livingston))
    alpha = 0.5  # Jeffreys / Dirichlet smoothing

    def fw_counts(tokens):
        c = Counter(t for t in tokens if t in FUNCTION_WORDS_SET)
        return np.array([c[w] for w in FUNCTION_WORDS], dtype=float)

    FUNCTION_WORDS_SET = set(FUNCTION_WORDS)
    X_cnt = np.vstack([fw_counts(d["tokens"]) for d in known])

    lopo_llr = np.zeros(len(known))
    for i in range(len(known)):
        X_tr = np.delete(X_cnt, i, axis=0)
        y_tr = np.delete(y, i)
        # Pool counts per author (Mosteller-Wallace rate estimation)
        c_m = X_tr[y_tr == 0].sum(axis=0) + alpha
        c_l = X_tr[y_tr == 1].sum(axis=0) + alpha
        p_m = c_m / c_m.sum()
        p_l = c_l / c_l.sum()
        log_ratio = np.log(p_l / p_m)
        lopo_llr[i] = float(np.dot(X_cnt[i], log_ratio))

    # Full fit on all 64 poems -> score disputed 1823
    c_m_all = X_cnt[y == 0].sum(axis=0) + alpha
    c_l_all = X_cnt[y == 1].sum(axis=0) + alpha
    p_m_all = c_m_all / c_m_all.sum()
    p_l_all = c_l_all / c_l_all.sum()
    log_ratio_all = np.log(p_l_all / p_m_all)

    x_disp = fw_counts(disputed["tokens"])
    disp_llr = float(np.dot(x_disp, log_ratio_all))
    # Posterior probability under equal 50/50 prior
    # Clip for numerical stability
    disp_prob_liv = 1.0 / (1.0 + math.exp(-max(min(disp_llr, 50), -50)))

    # Per-word evidence table for 1823
    word_evidence = []
    n_disp = len(disputed["tokens"])
    n_m_tot = sum(len(d["tokens"]) for d in moore)
    n_l_tot = sum(len(d["tokens"]) for d in livingston)
    for idx, w in enumerate(FUNCTION_WORDS):
        cnt_d = int(x_disp[idx])
        if cnt_d == 0:
            continue
        contrib = float(cnt_d * log_ratio_all[idx])
        word_evidence.append({
            "word": w,
            "count_1823": cnt_d,
            "rate_1823_per_1k": round(1000.0 * cnt_d / n_disp, 2),
            "rate_moore_per_1k": round(1000.0 * (X_cnt[y == 0, idx].sum()) / n_m_tot, 2),
            "rate_livingston_per_1k": round(1000.0 * (X_cnt[y == 1, idx].sum()) / n_l_tot, 2),
            "log_odds_per_occ": round(float(log_ratio_all[idx]), 4),
            "total_llr_contrib": round(contrib, 4),
        })
    word_evidence.sort(key=lambda r: abs(r["total_llr_contrib"]), reverse=True)

    # Also balanced poem-level L2 Logistic Regression on function-word frequencies (so long poems don't dominate)
    X_freq = X_cnt / np.maximum(X_cnt.sum(axis=1, keepdims=True), 1.0)
    x_disp_freq = x_disp / max(x_disp.sum(), 1.0)
    lr_fw_probs = np.zeros(len(known))
    for i in range(len(known)):
        sc = StandardScaler()
        Xtr = sc.fit_transform(np.delete(X_freq, i, axis=0))
        Xte = sc.transform(X_freq[i:i+1])
        clf = LogisticRegression(C=0.5, class_weight="balanced", max_iter=1000).fit(Xtr, np.delete(y, i))
        lr_fw_probs[i] = clf.predict_proba(Xte)[0, 1]
    sc_all = StandardScaler().fit(X_freq)
    clf_all = LogisticRegression(C=0.5, class_weight="balanced", max_iter=1000).fit(sc_all.transform(X_freq), y)
    disp_lr_fw_prob = float(clf_all.predict_proba(sc_all.transform(x_disp_freq.reshape(1, -1)))[0, 1])

    return {
        "nb_lopo_acc": float(accuracy_score(y, (lopo_llr > 0).astype(int))),
        "nb_lopo_auc": float(roc_auc_score(y, lopo_llr)),
        "nb_cm": confusion_matrix(y, (lopo_llr > 0).astype(int)).tolist(),
        "disputed_total_llr_liv_vs_moore": round(disp_llr, 4),
        "disputed_bayes_factor_liv_over_moore": round(math.exp(max(min(disp_llr, 30), -30)), 2),
        "disputed_posterior_prob_livingston": round(disp_prob_liv, 6),
        "poem_balanced_fw_lr_lopo_acc": float(accuracy_score(y, (lr_fw_probs > 0.5).astype(int))),
        "poem_balanced_fw_lr_lopo_auc": float(roc_auc_score(y, lr_fw_probs)),
        "poem_balanced_fw_lr_disputed_prob_livingston": round(disp_lr_fw_prob, 4),
        "disputed_winner": "livingston" if disp_llr > 0 else "moore",
        "top_15_function_word_drivers": word_evidence[:15],
        "top_livingston_markers_in_1823": [w for w in word_evidence if w["total_llr_contrib"] > 0][:10],
        "top_moore_markers_in_1823": [w for w in word_evidence if w["total_llr_contrib"] < 0][:10],
    }


# ---------------------------------------------------------------------------
# METHOD 4: Phonetic & Prosodic Meter Fingerprint (CMU Pronouncing Dict)
# ---------------------------------------------------------------------------
ARPABET_39 = [
    "AA", "AE", "AH", "AO", "AW", "AY", "B", "CH", "D", "DH", "EH", "ER", "EY",
    "F", "G", "HH", "IH", "IY", "JH", "K", "L", "M", "N", "NG", "OW", "OY",
    "P", "R", "S", "SH", "T", "TH", "UH", "UW", "V", "W", "Y", "Z", "ZH"
]
ARPABET_IDX = {p: i for i, p in enumerate(ARPABET_39)}


UNSTRESSED_MONOSYLLABLES = {
    "a", "an", "the", "of", "in", "to", "for", "with", "by", "on", "at", "as",
    "and", "but", "or", "nor", "was", "were", "is", "are", "had", "has", "have",
    "his", "her", "my", "our", "their", "your", "it", "its", "he", "she", "they",
    "we", "you", "that", "this", "when", "where", "while", "from", "up", "out",
    "all", "twas", "tis", "ere", "o'er", "thro", "tho", "so", "not", "be", "been",
    "would", "could", "should", "will", "shall", "can", "may", "might", "did", "do",
    "him", "them", "me", "us", "who", "which", "what", "how", "then", "than", "if",
}


def extract_prosodic_phonetic_features(doc):
    lines = [l.strip() for l in doc["norm_text"].splitlines() if l.strip()]
    syll_per_line = []
    anapest_hits = 0
    iamb_hits = 0
    trochee_hits = 0
    total_meter_lines = 0
    end_stopped = 0
    rhyme_parts = []
    phoneme_counts = np.zeros(len(ARPABET_39), dtype=float)
    total_phonemes = 0.0

    for ln in lines:
        if ln and ln[-1] in ".,;:!?\"'":
            end_stopped += 1
        words = re.findall(r"[a-z]+(?:'[a-z]+)?", ln.lower())
        if not words:
            continue
        stress_str = ""
        last_rp = None
        for w in words:
            lookup = w.replace("'", "")
            phones_list = pronouncing.phones_for_word(w) or pronouncing.phones_for_word(lookup)
            if phones_list:
                ph = phones_list[0]
                st = pronouncing.stresses(ph).replace("2", "1")
                if len(st) == 1 and w in UNSTRESSED_MONOSYLLABLES:
                    st = "0"
                stress_str += st
                for p in ph.split():
                    base_p = re.sub(r"\d", "", p)
                    if base_p in ARPABET_IDX:
                        phoneme_counts[ARPABET_IDX[base_p]] += 1.0
                        total_phonemes += 1.0
                last_rp = pronouncing.rhyming_part(ph)
            elif w in UNSTRESSED_MONOSYLLABLES:
                stress_str += "0"
        rhyme_parts.append(last_rp)
        if len(stress_str) >= 6:
            syll_per_line.append(len(stress_str))
            total_meter_lines += 1
            # Count classic foot transitions in scansion:
            # Anapestic tetrameter: >= 2 '001' feet (e.g. '001001001001')
            c_001 = len(re.findall(r"(?=001)", stress_str))
            c_0101 = len(re.findall(r"(?=0101)", stress_str))
            c_1010 = len(re.findall(r"(?=1010)", stress_str))
            if c_001 >= 2:
                anapest_hits += 1
            elif c_0101 >= 2:
                iamb_hits += 1
            elif c_1010 >= 2 and stress_str.startswith("1"):
                trochee_hits += 1

    # Rhyme scheme: AABB (adjacent pair rhyme) vs ABAB (alternating rhyme)
    aabb_hits = 0
    aabb_tot = 0
    abab_hits = 0
    abab_tot = 0
    for idx in range(0, len(rhyme_parts) - 1, 2):
        if rhyme_parts[idx] and rhyme_parts[idx + 1]:
            aabb_tot += 1
            if rhyme_parts[idx] == rhyme_parts[idx + 1]:
                aabb_hits += 1
    for idx in range(0, len(rhyme_parts) - 2):
        if rhyme_parts[idx] and rhyme_parts[idx + 2]:
            abab_tot += 1
            if rhyme_parts[idx] == rhyme_parts[idx + 2]:
                abab_hits += 1

    anapest_rate = anapest_hits / max(total_meter_lines, 1)
    iamb_rate = iamb_hits / max(total_meter_lines, 1)
    trochee_rate = trochee_hits / max(total_meter_lines, 1)
    aabb_rate = aabb_hits / max(aabb_tot, 1)
    abab_rate = abab_hits / max(abab_tot, 1)
    end_stop_rate = end_stopped / max(len(lines), 1)
    mean_syll = float(np.mean(syll_per_line)) if syll_per_line else 0.0
    std_syll = float(np.std(syll_per_line)) if syll_per_line else 0.0
    phoneme_rel = phoneme_counts / max(total_phonemes, 1.0)

    prosody_vec = np.array([anapest_rate, iamb_rate, trochee_rate, aabb_rate, abab_rate, end_stop_rate, mean_syll, std_syll])
    full_vec = np.concatenate([prosody_vec, phoneme_rel])
    summary = {
        "anapest_rate": round(anapest_rate, 4),
        "iamb_rate": round(iamb_rate, 4),
        "trochee_rate": round(trochee_rate, 4),
        "aabb_couplet_rate": round(aabb_rate, 4),
        "abab_alt_rate": round(abab_rate, 4),
        "end_stop_rate": round(end_stop_rate, 4),
        "mean_syllables_per_line": round(mean_syll, 2),
        "std_syllables_per_line": round(std_syll, 2),
    }
    return full_vec, prosody_vec, phoneme_rel, summary


def method4_prosody_phonetics(disputed, moore, livingston):
    known = moore + livingston
    y = np.array([0] * len(moore) + [1] * len(livingston))

    full_vecs, pros_vecs, phon_vecs, summaries = [], [], [], []
    for d in known:
        fv, pv, phv, sm = extract_prosodic_phonetic_features(d)
        full_vecs.append(fv)
        pros_vecs.append(pv)
        phon_vecs.append(phv)
        summaries.append({**sm, "id": d["id"], "author": d["author"], "genre": d["genre"]})

    X_full = np.vstack(full_vecs)
    X_pros = np.vstack(pros_vecs)
    X_phon = np.vstack(phon_vecs)

    d_full, d_pros, d_phon, d_sum = extract_prosodic_phonetic_features(disputed)

    def eval_lopo(X, x_d):
        probs = np.zeros(len(known))
        for i in range(len(known)):
            sc = StandardScaler()
            Xtr = sc.fit_transform(np.delete(X, i, axis=0))
            Xte = sc.transform(X[i:i+1])
            clf = LogisticRegression(C=0.5, class_weight="balanced", max_iter=1000).fit(Xtr, np.delete(y, i))
            probs[i] = clf.predict_proba(Xte)[0, 1]
        sc_all = StandardScaler().fit(X)
        clf_all = LogisticRegression(C=0.5, class_weight="balanced", max_iter=1000).fit(sc_all.transform(X), y)
        p_disp = float(clf_all.predict_proba(sc_all.transform(x_d.reshape(1, -1)))[0, 1])
        return {
            "lopo_acc": float(accuracy_score(y, (probs > 0.5).astype(int))),
            "lopo_auc": float(roc_auc_score(y, probs)),
            "cm": confusion_matrix(y, (probs > 0.5).astype(int)).tolist(),
            "disputed_prob_livingston": round(p_disp, 4),
            "disputed_winner": "livingston" if p_disp > 0.5 else "moore",
        }

    moore_anap = [s["anapest_rate"] for s in summaries if s["author"] == "moore"]
    liv_anap = [s["anapest_rate"] for s in summaries if s["author"] == "livingston"]
    moore_aabb = [s["aabb_couplet_rate"] for s in summaries if s["author"] == "moore"]
    liv_aabb = [s["aabb_couplet_rate"] for s in summaries if s["author"] == "livingston"]

    return {
        "combined_prosody_phoneme": eval_lopo(X_full, d_full),
        "prosody_meter_only": eval_lopo(X_pros, d_pros),
        "phoneme_39_only": eval_lopo(X_phon, d_phon),
        "disputed_1823_prosody": d_sum,
        "author_prosody_averages": {
            "moore_mean_anapest_rate": round(float(np.mean(moore_anap)), 4),
            "moore_max_anapest_rate": round(float(np.max(moore_anap)), 4),
            "moore_poems_over_50pct_anapest": int(sum(x >= 0.5 for x in moore_anap)),
            "livingston_mean_anapest_rate": round(float(np.mean(liv_anap)), 4),
            "livingston_max_anapest_rate": round(float(np.max(liv_anap)), 4),
            "livingston_poems_over_50pct_anapest": int(sum(x >= 0.5 for x in liv_anap)),
            "moore_mean_aabb_rate": round(float(np.mean(moore_aabb)), 4),
            "livingston_mean_aabb_rate": round(float(np.mean(liv_aabb)), 4),
        },
        "moore_top_anapestic_poems": sorted(
            [s for s in summaries if s["author"] == "moore"], key=lambda x: x["anapest_rate"], reverse=True
        )[:5],
        "livingston_top_anapestic_poems": sorted(
            [s for s in summaries if s["author"] == "livingston"], key=lambda x: x["anapest_rate"], reverse=True
        )[:5],
    }


# ---------------------------------------------------------------------------
# METHOD 5: Koppel & Winter General Impostors (GI) Method (1,000 trials)
# ---------------------------------------------------------------------------
def method5_general_impostors(disputed, moore, livingston, impostors, n_trials=1000):
    """
    Koppel & Winter (2014) General Impostors Method (2 apples-to-apples formulations):
      (A) GI-Author (Author-Profile Centroids): Compare Moore centroid & Livingston centroid
          against the 10 contemporary impostor poet centroids across 1,000 random 50% feature subspaces.
      (B) GI-MatchedDoc (Matched Document-Set Min-Distance): In each of 1,000 trials, sample
          k=10 poems from Moore, k=10 poems from Livingston, and k=10 poems from Impostors,
          and compare min cosine distance to 1823 on a random 50% feature subspace.
      Feature space = top 300 MFWs (Würzburg Cosine Delta space — standard for GI).
    """
    all_docs = moore + livingston + impostors
    vocab_mfw = build_mfw_vocab(all_docs, 300)
    X_mfw_all = np.vstack([doc_rel_freq(d["tokens"], vocab_mfw) for d in all_docs + [disputed]])
    mu_m = X_mfw_all[:-1].mean(axis=0)
    sd_m = X_mfw_all[:-1].std(axis=0)
    sd_m[sd_m == 0] = 1.0
    Z = (X_mfw_all - mu_m) / sd_m  # shape: (len(all_docs)+1, 300)

    n_m = len(moore)
    n_l = len(livingston)
    n_imp = len(impostors)
    n_feat = Z.shape[1]

    Z_moore = Z[:n_m]
    Z_liv = Z[n_m : n_m + n_l]
    Z_imp = Z[n_m + n_l : n_m + n_l + n_imp]
    z_disp = Z[-1]

    # Group impostor poems into author-level centroids (apples-to-apples with Moore & Livingston centroids)
    poet_names = sorted(set(d["impostor_poet"] for d in impostors))
    imp_author_centroids = []
    for p in poet_names:
        idxs = [i for i, d in enumerate(impostors) if d["impostor_poet"] == p]
        imp_author_centroids.append(Z_imp[idxs].mean(axis=0))
    Z_imp_authors = np.vstack(imp_author_centroids)

    def cos_dist_1d(a, b):
        return float(1.0 - np.dot(a, b) / ((np.linalg.norm(a) + 1e-12) * (np.linalg.norm(b) + 1e-12)))

    def cos_dist_mat(mat, v):
        vn = np.linalg.norm(v) + 1e-12
        mn = np.linalg.norm(mat, axis=1) + 1e-12
        return 1.0 - (mat @ v) / (mn * vn)

    def run_gi_author(z_target, cand_m_mat, cand_l_mat, imp_auth_mat, trials):
        c_m = cand_m_mat.mean(axis=0)
        c_l = cand_l_mat.mean(axis=0)
        wins_m_vs_imp = 0
        wins_l_vs_imp = 0
        wins_l_vs_m = 0
        wins_l_3way = 0
        wins_m_3way = 0
        wins_imp_3way = 0
        k_imp = min(5, imp_auth_mat.shape[0])

        for _ in range(trials):
            feat_idx = RNG.choice(n_feat, size=n_feat // 2, replace=False)
            imp_idx = RNG.choice(imp_auth_mat.shape[0], size=k_imp, replace=False)
            zt = z_target[feat_idx]
            dm = cos_dist_1d(c_m[feat_idx], zt)
            dl = cos_dist_1d(c_l[feat_idx], zt)
            best_imp = float(np.min(cos_dist_mat(imp_auth_mat[imp_idx][:, feat_idx], zt)))

            if dm < best_imp:
                wins_m_vs_imp += 1
            if dl < best_imp:
                wins_l_vs_imp += 1
            if dl < dm:
                wins_l_vs_m += 1
            best_all = min(dm, dl, best_imp)
            if dl == best_all:
                wins_l_3way += 1
            elif dm == best_all:
                wins_m_3way += 1
            else:
                wins_imp_3way += 1

        return {
            "gi_score_livingston_vs_impostors": round(wins_l_vs_imp / trials, 4),
            "gi_score_moore_vs_impostors": round(wins_m_vs_imp / trials, 4),
            "gi_head_to_head_livingston_vs_moore": round(wins_l_vs_m / trials, 4),
            "gi_3way_win_rate_livingston": round(wins_l_3way / trials, 4),
            "gi_3way_win_rate_moore": round(wins_m_3way / trials, 4),
            "gi_3way_win_rate_impostor": round(wins_imp_3way / trials, 4),
        }

    def run_gi_matched_doc(z_target, cand_m_mat, cand_l_mat, imp_doc_mat, trials, k=10):
        wins_m_vs_imp = 0
        wins_l_vs_imp = 0
        wins_l_vs_m = 0
        for _ in range(trials):
            feat_idx = RNG.choice(n_feat, size=n_feat // 2, replace=False)
            m_idx = RNG.choice(cand_m_mat.shape[0], size=k, replace=False)
            l_idx = RNG.choice(cand_l_mat.shape[0], size=k, replace=False)
            i_idx = RNG.choice(imp_doc_mat.shape[0], size=k, replace=False)
            zt = z_target[feat_idx]
            dm = float(np.min(cos_dist_mat(cand_m_mat[m_idx][:, feat_idx], zt)))
            dl = float(np.min(cos_dist_mat(cand_l_mat[l_idx][:, feat_idx], zt)))
            di = float(np.min(cos_dist_mat(imp_doc_mat[i_idx][:, feat_idx], zt)))
            if dm < di:
                wins_m_vs_imp += 1
            if dl < di:
                wins_l_vs_imp += 1
            if dl < dm:
                wins_l_vs_m += 1
        return {
            "gi_doc_livingston_vs_impostors": round(wins_l_vs_imp / trials, 4),
            "gi_doc_moore_vs_impostors": round(wins_m_vs_imp / trials, 4),
            "gi_doc_head_to_head_livingston_vs_moore": round(wins_l_vs_m / trials, 4),
        }

    disp_gi_author = run_gi_author(z_disp, Z_moore, Z_liv, Z_imp_authors, n_trials)
    disp_gi_doc = run_gi_matched_doc(z_disp, Z_moore, Z_liv, Z_imp, n_trials, k=10)

    # Strict Zero-Leakage LOPO-CV validation of GI (vocab + scaler fit strictly inside each fold!)
    m_h2h_ok, l_h2h_ok = 0, 0
    m_open_ok, l_open_ok = 0, 0
    for i in range(n_m):
        tr_m = [moore[j] for j in range(n_m) if j != i]
        tr_all = tr_m + livingston + impostors
        v_f = build_mfw_vocab(tr_all, 300)
        X_tr_f = np.vstack([doc_rel_freq(d["tokens"], v_f) for d in tr_all])
        mu_f = X_tr_f.mean(axis=0)
        sd_f = X_tr_f.std(axis=0)
        sd_f[sd_f == 0] = 1.0
        Z_tr_f = (X_tr_f - mu_f) / sd_f
        z_te = (doc_rel_freq(moore[i]["tokens"], v_f) - mu_f) / sd_f
        Z_m_f = Z_tr_f[:len(tr_m)]
        Z_l_f = Z_tr_f[len(tr_m):len(tr_m) + n_l]
        Z_i_f = Z_tr_f[len(tr_m) + n_l:]
        imp_c_f = np.vstack([Z_i_f[[k for k, d in enumerate(impostors) if d["impostor_poet"] == p]].mean(axis=0) for p in poet_names])
        res = run_gi_author(z_te, Z_m_f, Z_l_f, imp_c_f, 150)
        if res["gi_head_to_head_livingston_vs_moore"] < 0.5:
            m_h2h_ok += 1
        if res["gi_score_moore_vs_impostors"] >= 0.5:
            m_open_ok += 1
    for i in range(n_l):
        tr_l = [livingston[j] for j in range(n_l) if j != i]
        tr_all = moore + tr_l + impostors
        v_f = build_mfw_vocab(tr_all, 300)
        X_tr_f = np.vstack([doc_rel_freq(d["tokens"], v_f) for d in tr_all])
        mu_f = X_tr_f.mean(axis=0)
        sd_f = X_tr_f.std(axis=0)
        sd_f[sd_f == 0] = 1.0
        Z_tr_f = (X_tr_f - mu_f) / sd_f
        z_te = (doc_rel_freq(livingston[i]["tokens"], v_f) - mu_f) / sd_f
        Z_m_f = Z_tr_f[:n_m]
        Z_l_f = Z_tr_f[n_m:n_m + len(tr_l)]
        Z_i_f = Z_tr_f[n_m + len(tr_l):]
        imp_c_f = np.vstack([Z_i_f[[k for k, d in enumerate(impostors) if d["impostor_poet"] == p]].mean(axis=0) for p in poet_names])
        res = run_gi_author(z_te, Z_m_f, Z_l_f, imp_c_f, 150)
        if res["gi_head_to_head_livingston_vs_moore"] >= 0.5:
            l_h2h_ok += 1
        if res["gi_score_livingston_vs_impostors"] >= 0.5:
            l_open_ok += 1

    # Closest impostor poet centroids to 1823
    imp_author_dists = []
    for i, p in enumerate(poet_names):
        imp_author_dists.append({
            "poet": p,
            "cosine_dist_to_1823": round(cos_dist_1d(z_disp, Z_imp_authors[i]), 4),
        })
    imp_author_dists.sort(key=lambda x: x["cosine_dist_to_1823"])

    open_set_verdict = (
        "livingston_verified" if disp_gi_author["gi_score_livingston_vs_impostors"] >= 0.5
        else "moore_verified" if disp_gi_author["gi_score_moore_vs_impostors"] >= 0.5
        else "neither_verified_open_set"
    )

    return {
        "n_trials": n_trials,
        "n_impostor_poems": n_imp,
        "n_impostor_poets": len(poet_names),
        "disputed_1823_author_gi": disp_gi_author,
        "disputed_1823_matched_doc_gi": disp_gi_doc,
        "disputed_head_to_head_winner": "livingston" if disp_gi_author["gi_head_to_head_livingston_vs_moore"] > 0.5 else "moore",
        "disputed_open_set_verdict": open_set_verdict,
        "strict_lopo_h2h_acc_moore": round(m_h2h_ok / n_m, 4),
        "strict_lopo_h2h_acc_livingston": round(l_h2h_ok / n_l, 4),
        "strict_lopo_h2h_acc_overall": round((m_h2h_ok + l_h2h_ok) / (n_m + n_l), 4),
        "strict_lopo_open_set_recall_moore": round(m_open_ok / n_m, 4),
        "strict_lopo_open_set_recall_livingston": round(l_open_ok / n_l, 4),
        "closest_5_impostor_poets_to_1823": imp_author_dists[:5],
    }


# ---------------------------------------------------------------------------
# METHOD 6: 5,000-Permutation Null Test + Genre/Length Confounder Audit
# ---------------------------------------------------------------------------
def method6_permutation_and_confounders(disputed, moore, livingston):
    known = moore + livingston
    y = np.array([0] * len(moore) + [1] * len(livingston))
    vocab = build_mfw_vocab(known, 300)
    X_all = np.vstack([doc_rel_freq(d["tokens"], vocab) for d in known])
    mu = X_all.mean(axis=0)
    sd = X_all.std(axis=0)
    sd[sd == 0] = 1.0
    Z_all = (X_all - mu) / sd
    z_disp = (doc_rel_freq(disputed["tokens"], vocab) - mu) / sd

    # Observed Würzburg Cosine Delta margin (positive = favors Livingston)
    obs_cm = float(cosine(z_disp, Z_all[y == 0].mean(axis=0)))
    obs_cl = float(cosine(z_disp, Z_all[y == 1].mean(axis=0)))
    obs_margin = obs_cm - obs_cl

    # 5,000 label permutations across ALL 4 MFW cutoffs (100, 200, 300, 500)
    n_perm = 5000
    perm_sweep = {}
    for mfw_p in [100, 200, 300, 500]:
        v_p = build_mfw_vocab(known, mfw_p)
        Xp = np.vstack([doc_rel_freq(d["tokens"], v_p) for d in known])
        mup = Xp.mean(axis=0)
        sdp = Xp.std(axis=0)
        sdp[sdp == 0] = 1.0
        Zp = (Xp - mup) / sdp
        zdp = (doc_rel_freq(disputed["tokens"], v_p) - mup) / sdp
        zdp_n = np.linalg.norm(zdp) + 1e-12
        om = float(cosine(zdp, Zp[y == 0].mean(axis=0)) - cosine(zdp, Zp[y == 1].mean(axis=0)))
        pm = np.zeros(n_perm)
        for b in range(n_perm):
            yp = RNG.permutation(y)
            cm_p = Zp[yp == 0].mean(axis=0)
            cl_p = Zp[yp == 1].mean(axis=0)
            dm_p = 1.0 - np.dot(zdp, cm_p) / (zdp_n * (np.linalg.norm(cm_p) + 1e-12))
            dl_p = 1.0 - np.dot(zdp, cl_p) / (zdp_n * (np.linalg.norm(cl_p) + 1e-12))
            pm[b] = dm_p - dl_p
        p2 = float((np.sum(np.abs(pm) >= abs(om)) + 1) / (n_perm + 1))
        perm_sweep[f"mfw_{mfw_p}"] = {
            "observed_cosine_margin_liv_adv": round(om, 4),
            "z_score": round(float((om - np.mean(pm)) / (np.std(pm) + 1e-12)), 2),
            "p_value_two_sided": round(p2, 5),
        }
    p_two_sided = perm_sweep["mfw_300"]["p_value_two_sided"]
    perm_margins = np.array([0.0])  # placeholder; full sweep in perm_sweep

    # Genre/Meter Confounder Audit (Steelmanning Moore!)
    # Compare 1823 to 4 subgroups in the SAME z-space:
    #   (1) Moore Light/Humorous (n=18)
    #   (2) Moore Serious/Formal (n=10)
    #   (3) Livingston Light/Anapestic (n=18)
    #   (4) Livingston Serious/Religious/Family/Fable (n=15)
    m_light_idx = [i for i, d in enumerate(known) if d["author"] == "moore" and d["genre"] == "light_humorous"]
    m_serious_idx = [i for i, d in enumerate(known) if d["author"] == "moore" and d["genre"] == "serious_formal"]
    l_light_idx = [i for i, d in enumerate(known) if d["author"] == "livingston" and "light" in d["genre"]]
    l_nonlight_idx = [i for i, d in enumerate(known) if d["author"] == "livingston" and "light" not in d["genre"]]

    def subgroup_dist(idxs):
        c = Z_all[idxs].mean(axis=0)
        return round(float(cosine(z_disp, c)), 4)

    # Also test Moore Light/Humorous vs Livingston Non-Light (ultimate genre-adversarial test!)
    # Train char 3-5-gram SVM ONLY on Moore Light/Humorous vs Livingston Non-Light!
    m_light_docs = [known[i] for i in m_light_idx]
    l_nonlight_docs = [known[i] for i in l_nonlight_idx]
    adv_docs = m_light_docs + l_nonlight_docs
    adv_y = np.array([0] * len(m_light_docs) + [1] * len(l_nonlight_docs))
    vec_adv = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2, max_features=15000)
    X_adv = vec_adv.fit_transform([d["norm_text"].lower() for d in adv_docs])
    X_adv_disp = vec_adv.transform([disputed["norm_text"].lower()])
    lr_adv = LogisticRegression(C=2.0, class_weight="balanced", max_iter=1000).fit(X_adv, adv_y)
    adv_prob_liv = float(lr_adv.predict_proba(X_adv_disp)[0, 1])

    # Length-matched Würzburg Cosine Delta (all poems truncated to <= 545 words)
    trunc_tokens = [tokenize_words(truncate_to_words(d["norm_text"], 545)) for d in known]
    X_tr = np.vstack([doc_rel_freq(toks, vocab) for toks in trunc_tokens])
    mu_t = X_tr.mean(axis=0)
    sd_t = X_tr.std(axis=0)
    sd_t[sd_t == 0] = 1.0
    Z_tr = (X_tr - mu_t) / sd_t
    z_disp_t = (doc_rel_freq(disputed["tokens"], vocab) - mu_t) / sd_t
    tr_cm = float(cosine(z_disp_t, Z_tr[y == 0].mean(axis=0)))
    tr_cl = float(cosine(z_disp_t, Z_tr[y == 1].mean(axis=0)))

    # Closest 10 individual poems across BOTH authors to 1823 (Würzburg Cosine Delta)
    indiv = []
    for i, d in enumerate(known):
        indiv.append({
            "id": d["id"],
            "author": d["author"],
            "title": d["title"],
            "genre": d["genre"],
            "words": d["words"],
            "cosine_delta_to_1823": round(float(cosine(z_disp, Z_all[i])), 4),
        })
    indiv.sort(key=lambda x: x["cosine_delta_to_1823"])

    return {
        "permutation_null_test": {
            "n_permutations": n_perm,
            "mfw_sweep": perm_sweep,
            "primary_mfw300_p_two_sided": p_two_sided,
        },
        "genre_confounder_audit": {
            "n_moore_light_humorous": len(m_light_idx),
            "n_moore_serious_formal": len(m_serious_idx),
            "n_livingston_light_anapestic": len(l_light_idx),
            "n_livingston_serious_religious_fable": len(l_nonlight_idx),
            "cosine_dist_1823_to_moore_light": subgroup_dist(m_light_idx),
            "cosine_dist_1823_to_moore_serious": subgroup_dist(m_serious_idx),
            "cosine_dist_1823_to_livingston_light": subgroup_dist(l_light_idx),
            "cosine_dist_1823_to_livingston_nonlight": subgroup_dist(l_nonlight_idx),
            "genre_adversarial_char_lr_moore_light_vs_liv_nonlight_prob_liv": round(adv_prob_liv, 4),
            "does_liv_nonlight_still_beat_moore_light_cosine": subgroup_dist(l_nonlight_idx) < subgroup_dist(m_light_idx),
        },
        "length_matched_545w_control": {
            "cosine_dist_moore_545w": round(tr_cm, 4),
            "cosine_dist_livingston_545w": round(tr_cl, 4),
            "winner_545w": "livingston" if tr_cl < tr_cm else "moore",
        },
        "closest_10_individual_poems_to_1823": indiv[:10],
    }


def main():
    disputed, moore, livingston, impostors = load_corpus()
    print(f"Loaded: disputed=1 ({disputed['words']}w), moore={len(moore)}, livingston={len(livingston)}, impostors={len(impostors)}")

    print("Running Method 1: Burrows' & Würzburg Cosine Delta...")
    m1 = method1_deltas(disputed, moore, livingston)

    print("Running Method 2: Char 3-5-gram TF-IDF Linear SVM & Calibrated LR...")
    m2 = method2_char_ngrams(disputed, moore, livingston)

    print("Running Method 3: Mosteller-Wallace Function-Word Naive Bayes & Log-Odds...")
    m3 = method3_mosteller_wallace(disputed, moore, livingston)

    print("Running Method 4: Phonetic & Prosodic Meter Fingerprint (CMU Dict)...")
    m4 = method4_prosody_phonetics(disputed, moore, livingston)

    print("Running Method 5: Koppel & Winter General Impostors (1,000 trials)...")
    m5 = method5_general_impostors(disputed, moore, livingston, impostors, n_trials=1000)

    print("Running Method 6: 5,000-Permutation Null Test & Genre/Length Confounder Audit...")
    m6 = method6_permutation_and_confounders(disputed, moore, livingston)

    out = {
        "corpus_summary": {
            "disputed_words": disputed["words"],
            "disputed_lines": disputed["lines"],
            "moore_poems": len(moore),
            "moore_words": sum(d["words"] for d in moore),
            "livingston_poems": len(livingston),
            "livingston_words": sum(d["words"] for d in livingston),
            "impostor_poems": len(impostors),
            "impostor_words": sum(d["words"] for d in impostors),
        },
        "method1_deltas": m1,
        "method2_char_ngrams": m2,
        "method3_mosteller_wallace": m3,
        "method4_prosody_phonetics": m4,
        "method5_general_impostors": m5,
        "method6_permutation_and_confounders": m6,
    }

    out_path = RESULTS_DIR / "forensics_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nSaved complete forensics results to {out_path}")

    # Print crisp executive summary
    print("\n================ FORENSICS SUMMARY ================")
    print("M1 Würzburg Cosine Delta (MFW 300):", m1["mfw_300"])
    print("M2 Char 3-5-gram SVM/LR:", {k: v for k, v in m2.items() if not k.endswith("_cm")})
    print("M3 Mosteller-Wallace FW NB/LR:", {k: v for k, v in m3.items() if "top_" not in k and not k.endswith("_cm")})
    print("M4 Prosody+Phoneme:", m4["combined_prosody_phoneme"], "| Prosody only:", m4["prosody_meter_only"], "| Phoneme only:", m4["phoneme_39_only"])
    print("M4 Author prosody averages:", m4["author_prosody_averages"])
    print("M4 1823 prosody:", m4["disputed_1823_prosody"])
    print("M5 General Impostors (1000 trials):", m5["disputed_1823_author_gi"], "| Doc GI:", m5["disputed_1823_matched_doc_gi"], "| Strict LOPO h2h:", m5["strict_lopo_h2h_acc_overall"], "| Open-set verdict:", m5["disputed_open_set_verdict"])
    print("M6 Permutation null:", m6["permutation_null_test"])
    print("M6 Genre confounder:", m6["genre_confounder_audit"])
    print("M6 Length 545w control:", m6["length_matched_545w_control"])
    print("M6 Top 5 closest individual poems:", [(x["author"], x["title"], x["cosine_delta_to_1823"]) for x in m6["closest_10_individual_poems_to_1823"][:5]])


if __name__ == "__main__":
    main()
