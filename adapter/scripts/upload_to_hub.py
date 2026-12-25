"""Upload a LoRA adapter folder and its model card to the Hugging Face Hub.

Usage: python adapter/scripts/upload_to_hub.py <adapter_dir> <username>/<repo-name> [--private]

Log in first with `hf auth login`; this script never handles tokens.
"""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

CARD = Path(__file__).resolve().parents[1] / "model_card" / "README.md"
ALLOWED = {".safetensors", ".json", ".model", ".txt", ".jinja"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("adapter_dir")
    ap.add_argument("repo_id")
    ap.add_argument("--private", action="store_true")
    a = ap.parse_args()
    src = Path(a.adapter_dir)
    if not (src / "adapter_config.json").exists():
        sys.exit(f"{src} has no adapter_config.json")
    with tempfile.TemporaryDirectory() as tmp:
        for f in src.iterdir():
            if f.is_file() and f.suffix in ALLOWED:
                shutil.copy(f, tmp)
        text = CARD.read_text().replace("<hf-username>/<repo-name>", a.repo_id)
        (Path(tmp) / "README.md").write_text(text)
        print("Uploading:", sorted(p.name for p in Path(tmp).iterdir()))
        api = HfApi()
        api.create_repo(a.repo_id, private=a.private, exist_ok=True)
        api.upload_folder(folder_path=tmp, repo_id=a.repo_id)
    print("Done: https://huggingface.co/" + a.repo_id)


if __name__ == "__main__":
    main()
