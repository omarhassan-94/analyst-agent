"""Rebuild a standalone model from base + saved LoRA adapter (the merged copy is deleted after each training run).
Usage: python merge_adapter.py --base google/gemma-4-E4B-it --adapter /content/drive/MyDrive/analyst-agent-bench/adapters/gemma-4-e4b-it --out /content/merged/gemma-4-e4b-it"""
import argparse, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from train_lora import load_model

ap = argparse.ArgumentParser(); ap.add_argument("--base", required=True); ap.add_argument("--adapter", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
from transformers import AutoTokenizer, AutoProcessor
from peft import PeftModel
token = os.environ.get("HF_TOKEN")
model = PeftModel.from_pretrained(load_model(a.base, token), a.adapter).merge_and_unload()
pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
model.save_pretrained(a.out, safe_serialization=True)
AutoTokenizer.from_pretrained(a.adapter).save_pretrained(a.out)
try:
    AutoProcessor.from_pretrained(a.base, token=token).save_pretrained(a.out)
except Exception as e:
    print("no processor to copy:", repr(e)[:120])
print("merged model saved to", a.out)
