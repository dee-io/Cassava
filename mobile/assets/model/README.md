# Model assets

Two files belong here, both produced by the training pipeline:

| File | Committed | Produced by |
|---|---|---|
| `cassava_efficientnetb3.tflite` | No — large binary, gitignored | `python -m cassavaguard.export_tflite --model artifacts/cassava_efficientnetb3.keras --output-dir ../mobile/assets/model` |
| `labels.json` | Yes — it is the app/model contract | the same command |

`labels.json` is committed on purpose, and it is more than documentation:

- `src/services/tensor.ts` reads the model's input width, height and channel count
  from it, so the app follows the exported model's resolution automatically.
- The test suite checks its class order against `src/constants/diseases.ts`, so a
  taxonomy change on either side fails a test instead of silently shifting every
  prediction by one class.

If `cassava_efficientnetb3.tflite` is absent, `scripts/ensure-model.js` writes a placeholder
so Metro can still bundle, and the app runs in clearly-labelled demo mode.
