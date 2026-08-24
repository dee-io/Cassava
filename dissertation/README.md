# Dissertation

`YAHYA_AllChapters_EfficientNetB3.docx` — the write-up revised from the hybrid
MobileNetV2 + EfficientNetB0 design to a **modified EfficientNetB3** model.

## What changed

| Area | Change |
|---|---|
| Title (cover, declaration, certification) | "Using Hybrid Deep Learning" → "Using a Modified EfficientNetB3 Deep Learning Model" |
| 1.1, 1.2, 1.3, 1.4, 1.6 | Rationale rewritten around compound scaling and input resolution rather than complementary-branch fusion |
| 1.7 Definition of Terms | "Feature Fusion" → "Compound Scaling"; "Hybrid Deep Learning Model" → "Modified Deep Learning Model"; EfficientNetB0 entry → EfficientNetB3; "Cassava Green Mite" → "Cassava Green Mottle" |
| 2.4 | "Feature Fusion Strategies in Hybrid Models" → "EfficientNet and Compound Model Scaling" — section rewritten |
| 2.6 Research Gap | Gap restated as limited use of higher-capacity, higher-resolution architectures for mobile cassava detection |
| 3.3.1 | Input resolution 224 × 224 → 300 × 300, with the justification for B3's native size |
| 3.3.2 | Explains that the `[0, 1]` contract is converted in-graph for the pre-trained weights |
| 3.5, 3.5.1 | Architecture section rewritten: single backbone, replaced head, no fusion |
| 3.6 | Two-phase training restated for one backbone; BatchNorm freezing rationale added |
| 4.2, 4.5, 4.6 | Results narrative and baseline comparison rewritten |
| 5.1, 5.2, 5.4 | Summary, conclusion and further-studies rewritten (further studies now points at B4/B5 and transformers) |

Figures 3.1, 3.2, 3.3, 3.5 (two-phase training), 4.3 (comparison) and 2.2 —
which became a compound-scaling diagram in place of the fusion-strategy
comparison — were regenerated. Each is rendered at the exact pixel dimensions
of the image it replaced, so the embedded display sizes are unchanged.

### Green Mottle, not Green Mite

CGM is renamed throughout, from "Cassava Green Mite" to **"Cassava Green Mottle"**.
The original named the green mite, *Mononychellus tanajoa* — a pest. The Kaggle
dataset's own label for class 2 is "Cassava Green Mottle", a virus. They are
different organisms with different symptoms and different management, and the
model learns whatever the dataset labelled, so keeping the old name would have
described something the model never saw. `model/cassavaguard/config.py` and the
app's taxonomy carry the same correction.

Two mentions of "hybrid" remain on purpose: the Chapter Two review of
Sambasivam et al. (2025) and its entry in the references. That study genuinely
is a hybrid model, and describing it otherwise would misrepresent the source.

## Reproducing the revision

```bash
pip install python-docx matplotlib pillow
python make_figures.py                       # writes figures/
python rewrite_to_efficientnetb3.py ORIGINAL.docx OUTPUT.docx figures/
```

The wording lives in `revisions.json`, so it can be reviewed without reading
Python. It holds phrase-level substitutions (where a sentence stays valid once
the architecture is renamed), full-paragraph replacements keyed by a prefix of
the *original* text (where the argument itself had to change), and the figure
swaps. Paragraph styles and numbering survive because only the text of each
paragraph's first run is rewritten.

Every paragraph key must match something in the source document. A key written
against already-substituted text matches nothing and silently leaves the old
argument in place — which is exactly what happened to Section 1.6 in the first
revision — so the script now reports unmatched keys and exits non-zero.

## Still to do before submission

Chapter Four remains **projected placeholder values**, as the original document
states. Once the model is trained, replace Tables 4.1/4.2 and Figures 4.1–4.4
with the real output from `model/notebooks/CassavaGuard_Training.ipynb`.

The projected latency of 340 ms deserves particular scrutiny: a 300 × 300 input
carries roughly 1.8× the pixels of 224 × 224, so this figure must be measured on
a real handset against the 500 ms target rather than carried over.
