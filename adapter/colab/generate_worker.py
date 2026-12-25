"""Run one model over the benchmark prompts and save its DAX. One model per process, so GPU memory is fully freed after it.

Usage (the notebook calls this):
  python generate_worker.py --model Qwen/Qwen3.5-4B --prompts bench_prompts.jsonl --out predictions/qwen3.5-4b.jsonl
Safe to rerun: prompts already in --out are skipped. Greedy decoding, thinking mode off.
"""
import argparse, json, os, pathlib, re, time


def extract_dax(text):
    text = re.split(r"</s>|\[INST\]", text)[0]  # some models (Ministral) print the end token as text and keep going
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    fenced = re.search(r"```(?:dax|DAX|sql)?\s*\n(.*?)```", text, flags=re.S)
    if fenced:
        text = fenced.group(1)
    start = min([i for i in (text.find("DEFINE"), text.find("EVALUATE")) if i >= 0], default=0)
    return text[start:].strip()


def render(tokenizer, messages):
    try:
        return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except Exception:  # some templates reject a system role: fold it into the first user turn
        merged = [dict(m) for m in messages[1:]]
        merged[0]["content"] = messages[0]["content"] + "\n\n" + merged[0]["content"]
        return tokenizer.apply_chat_template(merged, tokenize=False, add_generation_prompt=True)


def generate_vllm(model, token_ids, max_new, max_len):  # token ids, so the start token is not added twice
    import torch
    from vllm import LLM, SamplingParams
    dtype = "bfloat16" if torch.cuda.is_bf16_supported() else "half"
    llm = LLM(model=model, dtype=dtype, max_model_len=max_len, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.95")), enable_prefix_caching=True, max_num_seqs=int(os.environ.get("MAX_SEQS", "32")))
    outputs = llm.generate([{"prompt_token_ids": ids} for ids in token_ids], SamplingParams(temperature=0.0, max_tokens=max_new, stop=["</s>", "[INST]"]))
    return [o.outputs[0].text for o in outputs]


def generate_hf(model, tokenizer, texts, max_new, batch=4):
    import torch
    from transformers import AutoModelForCausalLM
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    net = AutoModelForCausalLM.from_pretrained(model, torch_dtype=dtype, device_map="cuda")
    tokenizer.padding_side = "left"
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    results = [None] * len(texts)
    for s in range(0, len(order), batch):
        idx = order[s:s + batch]
        enc = tokenizer([texts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        with torch.no_grad():
            out = net.generate(**enc, max_new_tokens=max_new, do_sample=False)
        for i, row in zip(idx, out):
            results[i] = tokenizer.decode(row[enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--engine", default="vllm", choices=["vllm", "hf", "fake"])
    ap.add_argument("--max-new", type=int, default=1500)
    ap.add_argument("--max-len", type=int, default=8192)
    ap.add_argument("--conditions", default="A,B")
    ap.add_argument("--limit", type=int, default=0, help="only the first N prompts (for a quick test)")
    args = ap.parse_args()

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["key"] for l in out.open()} if out.exists() else set()
    rows = [json.loads(l) for l in open(args.prompts, encoding="utf-8")]
    rows = [r for r in rows if r["condition"] in args.conditions.split(",") and r["key"] not in done]
    if args.limit:
        rows = rows[:args.limit]
    if not rows:
        print("nothing to do: all prompts already have predictions")
        return
    started = time.time()
    if args.engine == "fake":
        texts = ["EVALUATE ROW(\"x\", 1)"] * len(rows)
    else:
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(args.model, token=os.environ.get("HF_TOKEN"))
        prompts = [render(tokenizer, r["messages"]) for r in rows]
        token_ids = [tokenizer(p, add_special_tokens=False)["input_ids"] for p in prompts]
        print(f"{len(prompts)} prompts, longest {max(map(len, token_ids))} tokens", flush=True)
        if args.engine == "vllm":
            texts = generate_vllm(args.model, token_ids, args.max_new, args.max_len)
        else:
            texts = generate_hf(args.model, tokenizer, prompts, args.max_new)
    with out.open("a", encoding="utf-8") as f:
        for r, text in zip(rows, texts):
            f.write(json.dumps({"key": r["key"], "set": r["set"], "id": r["id"], "condition": r["condition"], "model": args.model,
                                "dax": extract_dax(text), "raw": text}, ensure_ascii=False) + "\n")
    print(f"saved {len(rows)} predictions to {out} in {time.time() - started:.0f}s", flush=True)


if __name__ == "__main__":
    main()
