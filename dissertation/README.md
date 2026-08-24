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

## Chapter Four now carries measured results

The training run of 17 August 2026 replaced every projected value. Tables 4.1
and 4.2, the discussion in 4.2–4.6, and the Chapter Five summary and conclusion
are all written from `model/results/run_2026-08-17.json`:

| | |
|---|---|
| Test accuracy (Keras) | 86.79% |
| Test accuracy (TFLite, float16) | 85.92% |
| Weighted F1 | 0.866 |
| Macro F1 | 0.749 |
| Macro AUC-ROC | 0.966 |

Figure 3.4 was also **factually wrong** and is regenerated: it gave CBB as 2,448
and its counts summed to 22,758 rather than the dataset's 21,397. The real CBB
count is 1,087, which makes the imbalance considerably starker than the original
figure showed — and that imbalance is the main finding of Chapter Four.

`make_result_figures.py` regenerates Figures 3.4 and 4.2 from the results file.

## Still to do before submission

Three items, all named in the text rather than papered over:

1. **Baseline runs** for Figure 4.3 and Objective 3 — MobileNetV2 and
   EfficientNetB0 under identical conditions. Until these exist, the advantage
   of the compound-scaled architecture rests on the literature, not on this
   study's own experiment.
2. **Inference latency on a physical handset**, against the 500 ms target. A
   300 × 300 input carries ~1.8× the pixels of 224 × 224, so this must be
   measured, not carried over.
3. **The quantised model's size** as deployed.

Figures 4.1 (training curves) and 4.4 (ROC curves) exist from the run but are
not in this repository — export the PNGs from the notebook and drop them into
`figures/` as `diag_fig41.png` and `diag_fig44.png`, then re-run the rewrite.
