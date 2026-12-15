"""Optional multilingual training path. Downloads public model weights on invocation."""

import argparse
import csv
from pathlib import Path

from datasets import Dataset
from sklearn.model_selection import train_test_split
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    Trainer,
    TrainingArguments,
)

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset", type=Path, default=ROOT / "data/indian_messages.tsv"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "distilbert-output")
    args = parser.parse_args()
    with args.dataset.open(encoding="utf8", newline="") as file:
        rows = [
            {"text": r["text"], "label": int(r["label"])}
            for r in csv.DictReader(file, delimiter="\t")
        ]
    train, validation = train_test_split(
        rows, test_size=0.2, random_state=42, stratify=[r["label"] for r in rows]
    )
    checkpoint = "distilbert/distilbert-base-multilingual-cased"
    tokenizer = AutoTokenizer.from_pretrained(checkpoint)
    model = AutoModelForSequenceClassification.from_pretrained(checkpoint, num_labels=2)
    datasets = [
        Dataset.from_list(split).map(
            lambda batch: tokenizer(batch["text"], truncation=True, max_length=256),
            batched=True,
            remove_columns=["text"],
        )
        for split in (train, validation)
    ]
    trainer = Trainer(
        model=model,
        processing_class=tokenizer,
        train_dataset=datasets[0],
        eval_dataset=datasets[1],
        data_collator=DataCollatorWithPadding(tokenizer),
        args=TrainingArguments(
            output_dir=str(args.output),
            num_train_epochs=3,
            per_device_train_batch_size=8,
            eval_strategy="epoch",
            save_strategy="epoch",
            report_to=[],
        ),
    )
    trainer.train()
    print(trainer.evaluate())
    trainer.save_model(str(args.output))


if __name__ == "__main__":
    main()
