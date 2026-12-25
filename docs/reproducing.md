# Reproducing

The training data, benchmark prompts and per-model predictions are **not published**; they are generated from Fabric-hosted models and are git-ignored. The code to rebuild all of it is included.

## Prerequisites

- Python 3.10+, `pip install -e ".[dev]"`
- Access to a Microsoft Fabric workspace with the two semantic models; settings go in `.env` (see `.env.example`)
- A Colab GPU for training, serving and benchmark runs

## Steps

1. **Pull raw tables** (for independent answers): `adapter/datagen/contoso_pull.py`, and the AdventureWorks sample workbook via `adapter/datagen/reference.py`.
2. **Generate and verify examples:** `adapter/datagen/generate*.py`, then `assemble.py`, `variants.py`, `variants_new.py`. Each record's DAX is executed in Fabric and compared with a Python-computed answer.
3. **Build prompt files and fine-tune sets:** `adapter/scripts/make_prompts.py`, `make_contoso_prompts.py`, `make_freeform_prompts.py`, `make_finetune_data_v2.py`.
4. **Package for Colab:** `python adapter/scripts/package_colab_upload.py` creates `build/analyst-agent-bench/`.
5. **Train:** `adapter/notebooks/09_finetune_v2.ipynb` (uses `adapter/colab/train_lora.py`).
6. **Score:** `adapter/scripts/score_predictions.py`, `contoso_score.py`, `freeform_score.py`, `score_heldout.py`.
7. **Serve:** `adapter/notebooks/10_serve_writer.ipynb` runs vLLM on Colab behind a tunnel. Put the URL in `.env`.
8. **Agent evaluation:** `python evaluation/agent_eval.py`.

## Tests

```bash
pytest
```

The unit tests need no network, Fabric or model access.
