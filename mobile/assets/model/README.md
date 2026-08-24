# Model assets

Two files belong here, both produced by the training pipeline:

| File | Committed | Produced by |
|---|---|---|
| `cassava_hybrid.tflite` | No — large binary, gitignored | `python -m cassavaguard.export_tflite --model artifacts/cassava_hybrid.keras --output-dir ../mobile/assets/model` |
| `labels.json` | Yes — it is the app/model contract | the same command |

`labels.json` is committed on purpose: the app's test suite checks its class order and
input geometry against `src/constants/diseases.ts`, so a taxonomy change on either
side fails a test instead of silently shifting every prediction by one class.

If `cassava_hybrid.tflite` is absent, `scripts/ensure-model.js` writes a placeholder
so Metro can still bundle, and the app runs in clearly-labelled demo mode.
