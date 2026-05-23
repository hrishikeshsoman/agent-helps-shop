import json
import random
from pathlib import Path
from typing import List, Dict, Tuple

import spacy
from spacy.tokens import DocBin


RANDOM_SEED = 42
TRAIN_RATIO = 0.8

INPUT_JSON = Path("intents.json")
OUT_DIR = Path("spacy_data")
OUT_DIR.mkdir(exist_ok=True)

TRAIN_OUT = OUT_DIR / "train.spacy"
DEV_OUT = OUT_DIR / "dev.spacy"
LABELS_OUT = OUT_DIR / "labels.json"


def load_intents(path: Path) -> List[Dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "intents" not in data or not isinstance(data["intents"], list):
        raise ValueError("Invalid format: expected top-level key 'intents' as a list.")
    return data["intents"]


def flatten_examples(intents: List[Dict]) -> List[Tuple[str, str]]:
    pairs: List[Tuple[str, str]] = []
    for item in intents:
        intent = item.get("intent")
        examples = item.get("examples", [])
        if not intent or not isinstance(examples, list):
            continue
        for text in examples:
            text = (text or "").strip()
            if text:
                pairs.append((text, intent))
    if not pairs:
        raise ValueError("No training examples found.")
    return pairs


def make_docs(nlp, pairs: List[Tuple[str, str]], labels: List[str]) -> DocBin:
    db = DocBin(store_user_data=True)
    for text, gold_label in pairs:
        doc = nlp.make_doc(text)

        # Exclusive single-label classification:
        # cats[label] = 1.0 for the gold label, 0.0 for others.
        doc.cats = {label: 0.0 for label in labels}
        doc.cats[gold_label] = 1.0

        db.add(doc)
    return db


def main():
    random.seed(RANDOM_SEED)

    intents = load_intents(INPUT_JSON)
    pairs = flatten_examples(intents)

    labels = sorted({label for _, label in pairs})
    LABELS_OUT.write_text(json.dumps({"labels": labels}, indent=2), encoding="utf-8")

    random.shuffle(pairs)
    split_idx = int(len(pairs) * TRAIN_RATIO)
    train_pairs = pairs[:split_idx]
    dev_pairs = pairs[split_idx:]

    # Blank English pipeline is enough to create docs for textcat training data
    nlp = spacy.blank("en")

    train_db = make_docs(nlp, train_pairs, labels)
    dev_db = make_docs(nlp, dev_pairs, labels)

    train_db.to_disk(TRAIN_OUT)
    dev_db.to_disk(DEV_OUT)

    print(f"Loaded examples: {len(pairs)}")
    print(f"Labels: {labels}")
    print(f"Train: {len(train_pairs)} -> {TRAIN_OUT}")
    print(f"Dev:   {len(dev_pairs)} -> {DEV_OUT}")
    print(f"Labels saved -> {LABELS_OUT}")


if __name__ == "__main__":
    main()
