# Grammar-checking ASR output (North Sámi)

How we ran the Divvun/GiellaLT North Sámi grammar checker over the output of
several ASR models, and how to repeat it on a new data set.

## 1. Summary of what we did

**Goal.** Find out whether the Sámi grammar checker can say something useful
about ASR quality or help correct ASR output, in addition to WER/CER.

**Data.** 144 segments from *Ealli arkiiva – Sámi Litto doaimmain ja
goddešpnjagis 1970* (`..._VAD_001.wav` … ). For each segment we have a human
reference (`Ealliarkiiva_proofreading.txt`) and output from four ASR models:
Parakeet, Whisper_Old, wav2vec2, Whisper_New. 17 of the segments are yoik
(`[yoik]` in the reference). They are excluded from the WER/CER and from the
table below, but they are still in the grammar-check files.

All scripts are in this repository, see section 3 for the layout. The data
files are only kept locally (`data/` is in `.gitignore`), so ask Katri for a
copy of `data/ealli-arkiiva/` if you need to reproduce the numbers.

**Method.**

1. Merged the four model outputs into one vertical file and added the human
   reference to each segment (`compare_asrs.py`, `merge_reference.py`).
2. Ran the sentences, including the reference, through the North Sámi grammar
   checker with `gtgramtool gramcheck-asr-output`. Every sentence gets an error
   count, error types and a marked-up version of the sentence.
3. Went through the results by hand, tagging what the checker got right or
   wrong (see Step 6 in section 3), and sent a subset to Linda for checking
   (`..._grammarcheck_results_Linda.txt`).
4. Computed WER/CER separately with `compute_wer_cer.py`
   (`wer_cer_results.txt`).

**Results (127 non-yoik segments).**

| Producer    | Grammar-checker errors | Errors / 100 words | Segments with 0 errors | WER    | CER    |
|-------------|-----------------------:|-------------------:|-----------------------:|-------:|-------:|
| Reference   |                    158 |                5.7 |                     47 |      – |      – |
| Parakeet    |                    215 |                7.9 |                     39 | 42.3 % | 17.1 % |
| Whisper_Old |                    352 |               12.0 |                     19 | 57.8 % | 20.6 % |
| wav2vec2    |                    510 |               19.5 |                      7 | 48.3 % | 17.9 % |
| Whisper_New |                    621 |               17.4 |                      9 | 89.8 % | 42.0 % |

Whisper_New outputs more words than the reference (3 578 vs 2 773), so it
hallucinates or repeats. The yoik segments are especially bad. Including
them, Whisper_New gets 1 915 checker errors and a WER of 187 %. The
checker-error counts are from `..._grammarcheck_results.txt` and WER/CER from
`wer_cer_results.txt`, both in `data/ealli-arkiiva/`.

Most flagged errors are `typo` (≈ 2 600 across all producers and all 144
segments), followed by `punct-rihkku` (missing comma, ≈ 250). The rest are
real grammatical categories (`msyn-*`, `syn-*`, `real-*`), each rare.

**Conclusions / discussion points** (from `gramcheck_x_ASR_notes.txt`).

- The checker works best when only one or two things are wrong in a sentence.
  If the ASR output is wrong in almost every word, it is unrealistic to just
  take the grammar-checker output as a correction.
- Human errors and machine errors are very different. ASR can produce an
  entirely new context, so it is unclear how meaningful it is to "correct" it.
  Errors are also unpredictable, and it is harder to see which part of the
  sentence is the correct one.
- The checker is prescriptive. The reference (human) text is flagged too (158
  errors), so some flags are false positives or only reflect standard-language
  norms, not real transcription errors.
- Typical useful catches are subject–verb agreement and case/valency errors.
  Typo suggestions are often right on near-misses, for example
  *vahkosaččat → vahkkosaččat*, *radio → rádio*.
- The `typo` count is mostly a spelling/lexicon-coverage signal. The ranking by
  grammar-checker errors does not match WER/CER exactly. Parakeet is best on
  both, but Whisper_New has the worst WER/CER and fewer checker errors per word
  than wav2vec2. wav2vec2 often merges words into long compounds, which the
  checker counts as typos. The grammar categories are too rare to measure
  anything.

## 2. Requirements

Three pieces are needed:

| Piece | What it is | Where it comes from |
|-------|-----------|---------------------|
| `divvun-checker` | The command-line grammar checker (part of libdivvun) | apt package `divvun-gramcheck` (depends on `libdivvun0`) |
| `se.zcheck` | The North Sámi grammar-checker data, about 770 MB | apt package `giella-sme-speller`, installed to `/usr/share/voikko/4/se.zcheck` |
| `gtgramtool` | Python wrapper that runs the checker over an ASR file | GitHub: [divvun/GiellaLTGramTools](https://github.com/divvun/GiellaLTGramTools), installed with `pipx` |

The two apt packages are not in the normal Ubuntu repositories. They come from
the Apertium **nightly** repository, which also hosts the Giella language data.
The steps below are what we did on Ubuntu 25.10 ("questing"), with Python 3.13.

### 2.1 Add the Apertium nightly apt repository

```bash
wget -qO- https://apertium.projectjj.com/apt/install-nightly.sh | sudo bash
```

This script adds the repository for your Ubuntu release and its signing key.
It should create `/etc/apt/sources.list.d/apertium.list`, containing a line
like `deb http://apertium.projectjj.com/apt/nightly questing main`.
Check that the release name matches your system (`lsb_release -cs`). If it
doesn't, the script doesn't support your release yet. See the
[Apertium installation page](https://wiki.apertium.org/wiki/Install_Apertium_core_using_packaging)
for the manual steps.

You can read the script first if you prefer:
`wget -qO- https://apertium.projectjj.com/apt/install-nightly.sh | less`.
It starts by deleting any existing `/etc/apt/sources.list.d/apertium*` files,
so re-running it is safe but resets your Apertium repo configuration.

### 2.2 Install the checker and the North Sámi data

```bash
sudo apt-get update
sudo apt-get install libdivvun divvun-gramcheck
sudo apt-get install giella-sme
```

- `divvun-gramcheck` gives you the `divvun-checker` command (`libdivvun` is
  its library and is pulled in automatically).
- `giella-sme` is the North Sámi language data. It depends on
  `giella-sme-speller`, which contains `se.zcheck`. (You can install
  `giella-sme-speller` alone, which is enough for grammar checking.)
- The `se.zcheck` file is large. Make sure you have at least 2 GB free for the
  download and installation.

Other languages work the same way, for example `giella-smj` for Lule Sámi. The
archive name is the two-letter language code (`se.zcheck`, `smj.zcheck`, …).
List what is available with `apt-cache search giella-` or
`apt-cache search giella | grep speller`.

### 2.3 Install gtgramtool

```bash
sudo apt install pipx
pipx ensurepath          # then open a new terminal so ~/.local/bin is on PATH
pipx install -f git+https://github.com/divvun/GiellaLTGramTools
```

This installs the command `gtgramtool` into `~/.local/bin`. It needs Python 3.10
or newer. `pipx` puts it in its own virtual environment, so it doesn't touch
your other Python projects.

To update it later, run the same `pipx install -f ...` command again.

If you want to read or modify the code, clone it and install from the clone:

```bash
git clone https://github.com/divvun/GiellaLTGramTools.git
cd GiellaLTGramTools
pipx install -f .
```

(We have a clone in `~/git-speech/GiellaLTGramTools`. Note that its
`--cpus` option differs from the installed version, see Step 4.)

### 2.4 Verify the installation

```bash
which divvun-checker gtgramtool            # both should print a path
dpkg -l | grep -E "divvun-gramcheck|giella-sme"   # packages installed
ls -lh /usr/share/voikko/4/se.zcheck        # about 770 MB
gtgramtool gramcheck-asr-output --help      # shows the command and options
```

### 2.5 Keeping it up to date

The nightly repository changes often, and newer data means slightly different
grammar-checker results. To update:

```bash
sudo apt-get update
sudo apt-get install --only-upgrade divvun-gramcheck libdivvun0 giella-sme-speller
```

For a reproducible comparison, note the package versions and re-run all models
with the same versions. Ours were `divvun-gramcheck 0.3.12+g656~89ce5997-20` and
`giella-sme-speller 0.2.0+g35962~dadd7723-1`, with `GiellaLTGramTools` 1.16.0 (check with
`dpkg -s divvun-gramcheck giella-sme-speller | grep Version` and
`pipx list`).

### 2.6 Troubleshooting

| Problem | Fix |
|---------|-----|
| `Unable to locate package divvun-gramcheck` | The repo is missing. Redo 2.1 and run `sudo apt-get update`. Check `cat /etc/apt/sources.list.d/apertium.list` |
| The repo exists but has no packages for your release | Your Ubuntu release is too new or too old for the nightly repo. Check the repo's `dists/` list at http://apertium.projectjj.com/apt/nightly/dists/ |
| `gtgramtool: command not found` | Run `pipx ensurepath` and open a new terminal |
| `divvun-checker` can't find the archive | Check the path of `se.zcheck`, or point `--archive` at wherever it was installed (`dpkg -L giella-sme-speller`) |
| Out of memory or very slow | Use fewer processes, `--cpus half` or `--cpus single`. Each process loads the archive |
| Mac | See the [GiellaLT Mac guide](https://giellalt.github.io/infra/GettingStartedOnTheMac.html#installing-hfst-our-linguistic-compiler) (`install-nightly.sh`) |

### 2.7 Test that it works

Check that it works:

```bash
printf 'Dasto mun oktii oastten mun ledjen dalle.\n' \
  | divvun-checker --archive /usr/share/voikko/4/se.zcheck --variant smegram
```

This should print one JSON line with a `typo` error for *oastten*.

The tool picks the variant from the archive file name (`se.zcheck` → `smegram`).
Keep the name `se.zcheck`, or the variant will be wrong.

## 3. Step by step

Repository layout:

```
GRAMMAR_CHECKING_ASR_HOWTO.md   this file
scripts/
  compare_asrs.py               step 1: table -> vertical file
  merge_reference.py            step 2: add human references
  compute_wer_cer.py            WER/CER (skips [yoik] segments)
data/ealli-arkiiva/             input, grammar-check results and notes
```

The scripts read and write files in the **current directory** (the file names
are set at the top of each script). Run them from the data directory:

```bash
cd data/ealli-arkiiva
```

For a new data set, make a new folder under `data/` and edit the file names at
the top of the scripts.

### Step 1: put all ASR outputs in one table

Start with a tab-separated table: a header row, then per segment
`filename, Parakeet, filename, Whisper_Old, filename, wav2vec2, filename,
Whisper_New` (`sme_Comparison_4_models.txt`). Make it vertical:

```bash
python3 ../../scripts/compare_asrs.py
```

→ `sme_Comparison_4_models_vertical.txt`.

### Step 2: add the human reference

Put the references in a proofreading file with `FILE: <name>.wav` followed by
the reference text, then:

```bash
python3 ../../scripts/merge_reference.py
```

→ `sme_Comparison_4_models_vertical_v2_w_reference.txt`. Segments with no
reference get `[REFERENCE NOT FOUND]`, so check the printed counts (we got 144
matched, 0 not found). Running steps 1 and 2 on the data files reproduces our
`_vertical.txt` and `_v2_w_reference.txt` files.

### Step 3: the input format the grammar-check step needs

Every segment must look like this, with exactly **one tab per line** between
producer and text:

```
FILE: <name>.wav
  Reference:<TAB>text...
  Parakeet:<TAB>text...
  Whisper_Old:<TAB>text...
```

Why this matters:

- The parser (`asr_gramcheck.parse_asr_output`) takes every line containing a
  tab as `producer<TAB>sentence`. A second tab, for example in a pasted
  comment, crashes it with a "too many values to unpack" error.
- Identical sentences are only checked once and the result is copied to every
  producer that has them.
- Remove the manual notes (`#FP`, `FIX:` and so on) from the input. Use a clean
  file, not an already annotated results file.

### Step 4: run the grammar checker

```bash
gtgramtool gramcheck-asr-output /usr/share/voikko/4/se.zcheck \
    sme_Comparison_4_models_vertical_v2_w_reference.txt --cpus half
```

- `--cpus` is one of `single`, `half`, `three-quarters` or `full`. Use `half` if
  you need the machine for something else.
- Sentences are sent to `divvun-checker` in chunks of 10 in parallel. Loading
  the 770 MB archive takes a few seconds per process, so a few hundred
  sentences take minutes, not seconds.
- The output is written next to the input, replacing `.txt`:
  `sme_Comparison_4_models_vertical_v2_w_reference.grammarcheck_results.txt`.

> The CLI differs between versions. The installed pipx version (1.16.0) has
> `--cpus [single|half|three-quarters|full]`. The working copy in
> `~/git-speech/GiellaLTGramTools` (1.14.0 + local edits) takes `half`, `all` or
> a number. Run `gtgramtool gramcheck-asr-output --help` to see which one you
> have.

### Step 5: read the output

Per segment:

```
FILE: <name>.wav:
  Parakeet:<TAB>sentence<TAB>N errors<TAB>type:count, ...<TAB>marked-up sentence
```

Markup in the last column:

| Markup | Meaning |
|--------|---------|
| `{word}${typo\|sug1,sug2,...}` | spelling error (not in the lexicon), with suggestions |
| `{word}§{error-type\|suggestion}` | grammar error, with the suggested form |

Examples:

```
Nugo viššalit sámi {radio}${typo|rádio} guldaleaddjit ...
... {duhátovccičuođiguhttalot}§{msyn-gen-before-postp|duhátovccičuođiguđalogi} logu bealde
... viššalit{ sámeradioguldaleaddjit}§{punct-rihkku|, sámerádioguldaleaddjit} ...
```

Common error types: `typo`, `punct-rihkku` (missing comma),
`msyn-*` (morphosyntax: valency, case, numeral phrases),
`syn-*` (syntax, e.g. `syn-inf-after-soaitit`), `real-*` (real-word errors,
e.g. `real-alu-álo`).

Quick counts of error types:

```bash
grep -o '{[^{}]*}[§$]{[a-zA-Z0-9-]*|' *.grammarcheck_results.txt \
  | sed 's/.*[§$]{//; s/|//' | sort | uniq -c | sort -rn | head -20
```

### Step 6: manual review (what we did)

We read the results with the reference as the baseline and added tags at the
end of the lines:

| Tag | Meaning |
|-----|---------|
| `#TP` | the checker was right, a real error |
| `#FP` | false positive, the text is fine (often a flag on the reference itself) |
| `#FN` | false negative, an error was missed |
| `#FIX` / `#FIXED` | needs fixing / has been fixed. Under `FIX:` we put a corrected sentence |
| `#CHECK` | needs a second opinion |

Use a copy of the results file for this (see `..._Linda.txt` for the one we sent
out), because re-running the tool overwrites the generated file.

## 4. Doing it on another data set

1. Build a vertical file with a `Reference:` line plus one line per model.
2. Run Step 4.
3. Compare per-producer error counts. Divide by the number of words (the
   table above) so models that output more text are not penalised unfairly.
4. Run WER/CER (`python3 ../../scripts/compute_wer_cer.py`) on the same file.
   It reads `sme_Comparison_4_models_vertical_v2_w_reference.txt` and writes
   `wer_cer_results.txt`; change `INPUT`/`OUTPUT` at the top. It skips segments
   whose reference contains `[yoik]`. The earlier test set in
   `~/NB-ASR/test-set-experiment/` was done the same way.

## 5. Caveats

- The grammar checker is built for human-written text. It is no substitute for
  WER/CER against a reference, but a no-reference quality signal at best.
- The reference is not error-free by the checker's standard (only 47 of 127
  non-yoik reference segments have 0 flags). Always include the reference as the
  baseline.
- `typo` dominates. If you want to focus on grammar, ignore it by adding
  `-I typo` to the `divvun-checker` command in `asr_gramcheck.py`, or filter
  the output with `grep -v`.
- Do not trust suggestions blindly. Suggestions assume a mostly correct
  sentence, and with heavily wrong ASR output they are often meaningless.
