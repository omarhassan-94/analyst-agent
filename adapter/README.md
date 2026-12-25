# adapter: the DAX writer

Everything needed to build, train, evaluate and publish the fine-tuned DAX writer. Background in [docs/writer.md](../docs/writer.md).

| Folder | Contents |
|---|---|
| `datagen/` | Question builders, schema renaming, independent reference answers, dataset assembly |
| `scripts/` | Prompt builders, fine-tune set builders, scoring, Colab packaging |
| `colab/` | Training, generation and merge scripts that run on a Colab GPU |
| `notebooks/` | Step-by-step Colab notebooks |
| `benchmark/` | Free-form questions and score summaries |
| `model_card/` | The Hugging Face model card |

Generated data (`data/`) and per-question predictions are git-ignored.

## Publishing the adapter

```bash
hf auth login            # once, interactively
python adapter/scripts/upload_to_hub.py adapter/gemma-4-e4b-it-v2 OmarHassan-94/tandem-dax-writer-gemma-4-e4b-lora
```
