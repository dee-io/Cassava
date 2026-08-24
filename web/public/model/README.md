# Web model assets

Three kinds of file belong here, all produced by one command:

```bash
cd model
pip install -r requirements-web.txt
python -m cassavaguard.export_tfjs --model artifacts/cassava_efficientnetb3.keras
```

| File | Committed | What it is |
|---|---|---|
| `model.json` | No — regenerated per export | Graph topology and the weight manifest |
| `group1-shard*of*.bin` | No — large binaries, gitignored | The weights, in 4 MB shards |
| `labels.json` | **Yes** — it is the app/model contract | Class order, names, and the input contract |

`labels.json` is committed on purpose, and it is more than documentation:

- `src/services/tensor.ts` reads the model's input width, height and channel
  count from it, so the app follows the exported model's resolution
  automatically.
- `tests/labels.test.ts` checks its class order against
  `src/constants/diseases.ts`, so a taxonomy change on either side fails a test
  instead of silently shifting every prediction by one class.
- `src/services/classifier.ts` re-checks the deployed copy at load time, which
  catches a model that was re-exported at a different resolution after the app
  was built.

If `model.json` is absent, the app runs in clearly-labelled **demo mode**: the
interface is fully usable but every result is marked as placeholder output,
never as a diagnosis.

## Sharing one export between the two clients

The mobile app needs `.tflite`, the browser needs TensorFlow.js, and both come
from the same trained `.keras` file:

```bash
python -m cassavaguard.export_tflite --model artifacts/cassava_efficientnetb3.keras
python -m cassavaguard.export_tfjs   --model artifacts/cassava_efficientnetb3.keras
```

Both write their own `labels.json` from the same `DataConfig`, so the two
clients cannot disagree about what class 3 means.
