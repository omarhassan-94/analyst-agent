"""LoRA fine-tune one model on data/finetune/{train,val}_chat.jsonl, then merge the adapter into a standalone model.
One model per process so GPU memory is freed afterwards. Plain transformers + peft (no trainer wrapper) to stay robust to new model releases.

Usage (the notebook calls this):
  python train_lora.py --model google/gemma-4-E4B-it --train train_chat.jsonl --val val_chat.jsonl \
      --adapter-out /content/drive/MyDrive/analyst-agent-bench/adapters/gemma-4-e4b-it --merged-out /content/merged/gemma-4-e4b-it
Loss is computed on the DAX answer only. The prompt is rendered exactly as in generate_worker.py, so training and benchmark match.
"""
import argparse, json, os, pathlib, random, time


def render_prompt(tokenizer, messages):  # same logic as generate_worker.render
    try:
        return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False), messages
    except Exception:  # some templates reject a system role: fold it into the first user turn
        merged = [dict(m) for m in messages[1:]]
        merged[0]["content"] = messages[0]["content"] + "\n\n" + merged[0]["content"]
        return tokenizer.apply_chat_template(merged, tokenize=False, add_generation_prompt=True), merged


def full_text(tokenizer, msgs):
    try:
        return tokenizer.apply_chat_template(msgs, tokenize=False, enable_thinking=False)
    except Exception:
        return tokenizer.apply_chat_template(msgs, tokenize=False)


def build_examples(tokenizer, path, max_len, limit=0):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    if limit:
        rows = rows[:limit]
    out, fallback, too_long = [], 0, 0
    for r in rows:
        prompt, used = render_prompt(tokenizer, r["messages"][:-1])
        answer = r["messages"][-1]["content"]
        full = full_text(tokenizer, used + [{"role": "assistant", "content": answer}])
        if full.startswith(prompt) and answer in full[len(prompt):]:
            completion = full[len(prompt):]            # includes the model's own end-of-turn marker
        else:
            completion = answer + (tokenizer.eos_token or "")
            fallback += 1
        p_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
        c_ids = tokenizer(completion, add_special_tokens=False)["input_ids"]
        if len(p_ids) + len(c_ids) > max_len:
            too_long += 1
            continue
        out.append({"input_ids": p_ids + c_ids, "labels": [-100] * len(p_ids) + c_ids})
    print(f"{path}: {len(out)} examples, {fallback} used the fallback ending, {too_long} dropped as too long", flush=True)
    return out


class Collator:
    def __init__(self, pad_id):
        self.pad_id = pad_id

    def __call__(self, batch):
        import torch
        n = max(len(b["input_ids"]) for b in batch)
        ids = torch.full((len(batch), n), self.pad_id, dtype=torch.long)
        lab = torch.full((len(batch), n), -100, dtype=torch.long)
        att = torch.zeros((len(batch), n), dtype=torch.long)
        for i, b in enumerate(batch):
            k = len(b["input_ids"])
            ids[i, :k] = torch.tensor(b["input_ids"])
            lab[i, :k] = torch.tensor(b["labels"])
            att[i, :k] = 1
        return {"input_ids": ids, "labels": lab, "attention_mask": att}


def load_model(name, token):
    import torch
    from transformers import AutoModelForCausalLM
    try:
        return AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16, token=token, device_map={"": 0})
    except Exception as e:  # multimodal checkpoints may need the image-text class
        print("AutoModelForCausalLM failed, trying AutoModelForImageTextToText:", repr(e)[:200], flush=True)
        from transformers import AutoModelForImageTextToText
        return AutoModelForImageTextToText.from_pretrained(name, dtype=torch.bfloat16, token=token, device_map={"": 0})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--train", required=True)
    ap.add_argument("--val", required=True)
    ap.add_argument("--adapter-out", required=True)
    ap.add_argument("--merged-out", required=True)
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--accum", type=int, default=4)
    ap.add_argument("--max-len", type=int, default=2048)
    ap.add_argument("--limit", type=int, default=0, help="use only N training rows and a few steps (quick test)")
    args = ap.parse_args()

    import torch
    from transformers import AutoTokenizer, Trainer, TrainingArguments
    from peft import LoraConfig, get_peft_model
    token = os.environ.get("HF_TOKEN")
    random.seed(0)
    started = time.time()

    tok = AutoTokenizer.from_pretrained(args.model, token=token)
    train = build_examples(tok, args.train, args.max_len, args.limit)
    val = build_examples(tok, args.val, args.max_len, 16 if args.limit else 0)
    first = train[0]
    print("prompt tokens:", sum(1 for x in first["labels"] if x == -100), "answer tokens:", sum(1 for x in first["labels"] if x != -100), flush=True)
    print("answer decodes to:", repr(tok.decode([x for x in first["labels"] if x != -100])[-120:]), flush=True)

    model = load_model(args.model, token)
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    cfg = LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.0, target_modules="all-linear", task_type="CAUSAL_LM")
    model = get_peft_model(model, cfg)
    model.print_trainable_parameters()

    pathlib.Path(args.adapter_out).mkdir(parents=True, exist_ok=True)
    steps_per_epoch = max(1, len(train) // (args.batch * args.accum))
    warmup = max(1, int(0.03 * steps_per_epoch * args.epochs))   # a step count: works in every transformers version
    kwargs = dict(
        output_dir=args.adapter_out + "/checkpoints", per_device_train_batch_size=args.batch, per_device_eval_batch_size=args.batch,
        gradient_accumulation_steps=args.accum, num_train_epochs=args.epochs, max_steps=8 if args.limit else -1,
        learning_rate=args.lr, lr_scheduler_type="cosine", warmup_steps=warmup, bf16=True, logging_steps=5,
        eval_strategy="epoch" if not args.limit else "no", save_strategy="epoch" if not args.limit else "no",
        save_total_limit=3, load_best_model_at_end=not args.limit, metric_for_best_model="eval_loss", greater_is_better=False,
        report_to="none", remove_unused_columns=False, seed=0)
    import inspect
    accepted = set(inspect.signature(TrainingArguments.__init__).parameters)
    skipped = [k for k in kwargs if k not in accepted]
    if skipped:
        print("this transformers version does not know these settings, skipping:", skipped, flush=True)
    targs = TrainingArguments(**{k: v for k, v in kwargs.items() if k in accepted})
    trainer = Trainer(model=model, args=targs, train_dataset=train, eval_dataset=val, data_collator=Collator(tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id))
    trainer.train()
    if not args.limit:
        print("final eval:", trainer.evaluate(), flush=True)
    model.save_pretrained(args.adapter_out)          # the small adapter, kept on Drive
    tok.save_pretrained(args.adapter_out)

    merged = model.merge_and_unload()                  # standalone model for generation, kept on the local disk
    pathlib.Path(args.merged_out).mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(args.merged_out, safe_serialization=True)
    tok.save_pretrained(args.merged_out)
    try:  # multimodal models (Gemma) need their processor files next to the weights, or vLLM refuses to load them
        from transformers import AutoProcessor
        AutoProcessor.from_pretrained(args.model, token=token).save_pretrained(args.merged_out)
        print("processor files copied", flush=True)
    except Exception as e:
        print("no processor to copy (fine for text-only models):", repr(e)[:150], flush=True)
    print(f"done in {time.time() - started:.0f}s; adapter in {args.adapter_out}, merged model in {args.merged_out}", flush=True)


if __name__ == "__main__":
    main()
