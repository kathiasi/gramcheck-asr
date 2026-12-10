#!/usr/bin/env python3
"""
Compute Word Error Rate (WER) and Character Error Rate (CER)
for 4 ASR models against human reference transcriptions.

Uses sme_Comparison_4_models_vertical_v2_w_reference.txt which already contains
Reference: lines.
"""

import re
import unicodedata

INPUT = "sme_Comparison_4_models_vertical_v2_w_reference.txt"
OUTPUT = "wer_cer_results.txt"

MODELS = ["Reference", "Parakeet", "Whisper_Old", "wav2vec2", "Whisper_New"]
EVAL_MODELS = ["Parakeet", "Whisper_Old", "wav2vec2", "Whisper_New"]


def edit_distance(seq_a, seq_b):
    """Standard dynamic programming edit distance (insertions, deletions, substitutions)."""
    la, lb = len(seq_a), len(seq_b)
    # Use two rows to save memory
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        curr = [i] + [0] * lb
        for j in range(1, lb + 1):
            if seq_a[i - 1] == seq_b[j - 1]:
                curr[j] = prev[j - 1]
            else:
                curr[j] = 1 + min(prev[j - 1], prev[j], curr[j - 1])
        prev = curr
    return prev[lb]


def normalize(text):
    """Lowercase and normalize unicode (NFC)."""
    return unicodedata.normalize("NFC", text.lower().strip())


def wer(ref, hyp):
    ref_words = normalize(ref).split()
    hyp_words = normalize(hyp).split()
    if len(ref_words) == 0:
        return None, 0, 0
    dist = edit_distance(ref_words, hyp_words)
    return dist / len(ref_words), dist, len(ref_words)


def cer(ref, hyp):
    ref_chars = list(normalize(ref).replace(" ", ""))
    hyp_chars = list(normalize(hyp).replace(" ", ""))
    if len(ref_chars) == 0:
        return None, 0, 0
    dist = edit_distance(ref_chars, hyp_chars)
    return dist / len(ref_chars), dist, len(ref_chars)


# --- Parse the v2 file ---
records = []  # list of dicts: {filename, Reference, Parakeet, ...}

with open(INPUT, encoding="utf-8") as f:
    content = f.read()

# Split into file blocks
blocks = re.split(r"(?=^FILE:)", content, flags=re.MULTILINE)

for block in blocks:
    block = block.strip()
    if not block.startswith("FILE:"):
        continue
    entry = {}
    for line in block.splitlines():
        # FILE: header
        m = re.match(r"^FILE:\s*(.+\.wav)", line)
        if m:
            entry["filename"] = m.group(1).strip()
            continue
        # Model lines: "  ModelName:\ttext"
        m = re.match(r"^\s+(\w+(?:_\w+)?):\t(.+)$", line)
        if m:
            model_name = m.group(1)
            text = m.group(2).strip()
            if model_name in MODELS:
                entry[model_name] = text
    if "filename" in entry and "Reference" in entry:
        records.append(entry)

yoik_count = sum(1 for r in records if "[yoik]" in r.get("Reference", "").lower())
print(f"Parsed {len(records)} segments. Skipping {yoik_count} [yoik] segment(s). Evaluating {len(records) - yoik_count}.\n")

# --- Compute per-segment and aggregate WER/CER ---
results = {m: {"wer_errors": 0, "wer_ref_words": 0,
               "cer_errors": 0, "cer_ref_chars": 0,
               "per_file": []} for m in EVAL_MODELS}

for rec in records:
    ref_text = rec.get("Reference", "")
    if "[yoik]" in ref_text.lower():
        continue
    for model in EVAL_MODELS:
        hyp_text = rec.get(model, "")
        w_rate, w_err, w_ref = wer(ref_text, hyp_text)
        c_rate, c_err, c_ref = cer(ref_text, hyp_text)
        results[model]["wer_errors"] += w_err
        results[model]["wer_ref_words"] += w_ref
        results[model]["cer_errors"] += c_err
        results[model]["cer_ref_chars"] += c_ref
        results[model]["per_file"].append({
            "filename": rec["filename"],
            "wer": w_rate,
            "cer": c_rate,
        })

# --- Print and save results ---
lines_out = []

def out(s=""):
    print(s)
    lines_out.append(s + "\n")

out("=" * 70)
out("ASR Evaluation: WER and CER (vs. human reference)")
out("=" * 70)
out()

# Overall summary table
out(f"{'Model':<15}  {'WER':>8}  {'CER':>8}  {'WER errors':>12}  {'Ref words':>10}  {'CER errors':>12}  {'Ref chars':>10}")
out("-" * 85)
for model in EVAL_MODELS:
    r = results[model]
    overall_wer = r["wer_errors"] / r["wer_ref_words"] if r["wer_ref_words"] else float("nan")
    overall_cer = r["cer_errors"] / r["cer_ref_chars"] if r["cer_ref_chars"] else float("nan")
    out(f"{model:<15}  {overall_wer:>7.2%}  {overall_cer:>7.2%}  {r['wer_errors']:>12}  {r['wer_ref_words']:>10}  {r['cer_errors']:>12}  {r['cer_ref_chars']:>10}")

out()
out("=" * 70)
out("Per-segment scores")
out("=" * 70)

# Header
header = f"{'Filename':<65}" + "".join(f"  {m+':WER':>14}  {m+':CER':>14}" for m in EVAL_MODELS)
out(header)
out("-" * (65 + len(EVAL_MODELS) * 32))

filtered_records = [r for r in records if "[yoik]" not in r.get("Reference", "").lower()]
for i, rec in enumerate(filtered_records):
    fname = rec["filename"]
    row = f"{fname:<65}"
    for model in EVAL_MODELS:
        pf = results[model]["per_file"][i]
        w = f"{pf['wer']:.2%}" if pf["wer"] is not None else "N/A"
        c = f"{pf['cer']:.2%}" if pf["cer"] is not None else "N/A"
        row += f"  {w:>14}  {c:>14}"
    out(row)

with open(OUTPUT, "w", encoding="utf-8") as f:
    f.writelines(lines_out)

print(f"\nFull results saved to {OUTPUT}")
