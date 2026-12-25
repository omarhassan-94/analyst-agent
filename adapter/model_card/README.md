---
base_model: google/gemma-4-E4B-it
library_name: peft
license: gemma
language:
- en
tags:
- dax
- power-bi
- text-to-dax
- lora
- peft
pipeline_tag: text-generation
---

# Tandem DAX writer (Gemma 4 E4B LoRA)

A LoRA adapter for `google/gemma-4-E4B-it` that writes **DAX queries for Power BI semantic models** from a structured request. It is the "writer" half of [Tandem](https://github.com/omarhassan-94/analyst-agent), a two-agent analytics system: an analyst model plans and interprets, and this small model writes the DAX.

## Intended use

Given a request that lists the tables, exact column names, measures, filters, output columns and sort order, return one DAX query. It is not a general chat model and does not plan or explain.

## Prompt format

A system prompt (see `writer_prompt.py` in the repository) followed by a request with these keys: `request`, `tables`, `columns`, `measures`, `filters`, `output_columns`, `sort`. The reply is a single DAX query.

## Usage

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base = "google/gemma-4-E4B-it"
tok = AutoTokenizer.from_pretrained(base)
model = AutoModelForCausalLM.from_pretrained(base, torch_dtype="bfloat16", device_map="auto")
model = PeftModel.from_pretrained(model, "OmarHassan-94/tandem-dax-writer-gemma-4-e4b-lora")
```

For serving, vLLM can load the adapter with `--enable-lora --lora-modules dax=OmarHassan-94/tandem-dax-writer-gemma-4-e4b-lora`.

## Training data

Fully **synthetic**: question/DAX pairs were generated with an LLM-assisted pipeline, built on the AdventureWorks sales model and **validated against the real semantic model in Microsoft Fabric**. To stop the model memorising one schema, the same examples were replayed with generic, renamed tables, columns and measures. Contoso, a second model never used for training, serves as an unseen test. Each query is executed and its result compared with an answer computed independently in Python from the raw tables; only matching examples are kept. Examples are replayed under renamed schemas so the model uses the names it is given. 2,784 training and 108 validation examples. The dataset is not released.

## Training

LoRA rank 16, alpha 32, dropout 0, all linear layers, bf16, learning rate 2e-4 (cosine), 3 epochs, effective batch 16, max length 2048, loss on the answer only, best checkpoint by validation loss.

## Results (execution accuracy)

| Benchmark | Base | This adapter |
|---|---|---|
| AdventureWorks, original names | 7% | 93% |
| AdventureWorks, renamed schemas | 6% | 83% |
| Contoso (unseen model) | 19% | 83% |

## How to use it well

This adapter is meant to be a **second layer** behind a planner, not a stand-alone analyst. It writes reliably when each request is simple and precise: one clear question, exact column names, explicit filters. For a complex question, do not hand it over whole. Break it into smaller, simpler queries, run them, and combine the results in code or with a stronger model. In the full Tandem system an analyst agent does this decomposition; the model card here covers only the writer.

## Limitations

- It improved sharply over the base model on the questions it was trained for, but it still struggles with completely new or untouched question types: held-out shapes were solved in only a few percent of cases in a single pass. Simplify the task or decompose it first.
- Trained on two sales-style models; other domains need new examples.
- Always validate generated DAX before use; it can reference columns that do not exist.

## License

The adapter is released under the [Gemma Terms of Use](https://ai.google.dev/gemma/terms) because it is derived from a Gemma model. The accompanying code is MIT.
