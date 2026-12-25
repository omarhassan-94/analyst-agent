"""Builds the folder the Colab notebooks expect (My Drive/analyst-agent-bench/) from the repository, so it is never stored twice.

    PYTHONPATH=src python adapter/scripts/package_colab_upload.py

Output: build/analyst-agent-bench/ (git-ignored). Upload its contents to Google Drive. Prompts and training files are generated
locally first (see docs/reproducing.md); files that do not exist yet are reported, not skipped silently."""
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "analyst-agent-bench"
SOURCES = {
    "notebooks": sorted((ROOT / "adapter" / "notebooks").glob("*.ipynb")),
    "colab": sorted((ROOT / "adapter" / "colab").glob("*.py")),
    "prompts": sorted((ROOT / "adapter" / "benchmark" / "prompts").glob("*.jsonl")),
    "training data": [ROOT / "data" / "finetune" / n for n in ("train_chat.jsonl", "val_chat.jsonl", "train_v2_chat.jsonl", "val_v2_chat.jsonl")],
}

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
for kind, files in SOURCES.items():
    for f in files:
        if f.exists():
            shutil.copy(f, OUT / f.name)
        else:
            print(f"missing ({kind}): {f.relative_to(ROOT)}  run the generator scripts first")
print(f"{len(list(OUT.iterdir()))} files in {OUT}")
