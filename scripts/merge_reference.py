#!/usr/bin/env python3
"""
Merge human reference transcriptions from Ealliarkiiva_proofreading.txt
into sme_Comparison_4_models_vertical.txt, inserting a Reference: line
after each FILE: header.
"""

import re

PROOFREADING = "Ealliarkiiva_proofreading.txt"
VERTICAL = "sme_Comparison_4_models_vertical.txt"
OUTPUT = "sme_Comparison_4_models_vertical_v2_w_reference.txt"

# --- Parse proofreading file into {filename: reference_text} ---
references = {}
with open(PROOFREADING, encoding="utf-8") as f:
    content = f.read()

# Split on FILE: markers
blocks = re.split(r"(?=^FILE:)", content, flags=re.MULTILINE)
for block in blocks:
    block = block.strip()
    if not block.startswith("FILE:"):
        continue
    lines = block.splitlines()
    filename = lines[0][len("FILE:"):].strip()
    # Reference text is everything after the FILE: line (strip blank lines)
    ref_lines = [l for l in lines[1:] if l.strip()]
    if ref_lines:
        references[filename] = " ".join(ref_lines)

# --- Process vertical file, inserting Reference: lines ---
output_lines = []
with open(VERTICAL, encoding="utf-8") as f:
    lines = f.readlines()

i = 0
while i < len(lines):
    line = lines[i]
    output_lines.append(line)

    # Detect FILE: header
    m = re.match(r"^FILE:\s*(.+\.wav)\s*$", line)
    if m:
        filename = m.group(1).strip()
        ref = references.get(filename, "[REFERENCE NOT FOUND]")
        output_lines.append(f"  Reference:\t{ref}\n")

    i += 1

with open(OUTPUT, "w", encoding="utf-8") as f:
    f.writelines(output_lines)

print(f"Written {OUTPUT}")
print(f"References matched: {sum(1 for l in output_lines if l.startswith('  Reference:\t') and 'NOT FOUND' not in l)}")
print(f"References not found: {sum(1 for l in output_lines if 'REFERENCE NOT FOUND' in l)}")
