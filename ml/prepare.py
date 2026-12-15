"""Merge local samples, optional UCI SMS data, and explicitly reviewed feedback."""

import argparse
import csv
import tarfile
from email import policy
from email.parser import BytesParser
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "data"
FIELDS = ("label", "category", "text", "source")


def archive_messages(path, label):
    """Read plain-text MIME bodies without opening email links or extracting files."""
    with tarfile.open(path, mode="r|bz2") as archive:
        for entry in archive:
            if (
                not entry.isfile()
                or entry.name.endswith("/cmds")
                or entry.size > 200_000
            ):
                continue
            with archive.extractfile(entry) as raw:
                email = BytesParser(policy=policy.default).parse(raw)
                body = email.get_body(preferencelist=("plain",))
                if body is None or body.get_content_disposition() == "attachment":
                    continue
                try:
                    message = body.get_content().strip()
                except (LookupError, UnicodeError):
                    continue
                if len(message) >= 20:
                    yield dict(
                        label=label,
                        category="Uncategorized",
                        text=message[:2000],
                        source="apache_email",
                    )


def rows(args):
    with (ROOT / "indian_messages.tsv").open(encoding="utf8", newline="") as file:
        yield from csv.DictReader(file, delimiter="\t")
    if args.uci:
        with zipfile.ZipFile(args.uci) as archive:
            for line in archive.read("SMSSpamCollection").decode("utf8").splitlines():
                label, separator, message = line.partition("\t")
                if separator and label in {"ham", "spam"}:
                    yield dict(
                        label=int(label == "spam"),
                        category="Uncategorized",
                        text=message,
                        source="uci_sms",
                    )
    if args.apache_ham:
        yield from archive_messages(args.apache_ham, 0)
    if args.apache_spam:
        yield from archive_messages(args.apache_spam, 1)
    if args.reviewed:
        with args.reviewed.open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                if row.get("label") in {"0", "1"} and row.get("text"):
                    yield dict(
                        label=row["label"],
                        category=row.get("category", "Uncategorized"),
                        text=row["text"],
                        source="reviewed",
                    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uci", type=Path)
    parser.add_argument("--apache-ham", type=Path)
    parser.add_argument("--apache-spam", type=Path)
    parser.add_argument("--reviewed", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "merged.tsv")
    args = parser.parse_args()
    unique = {}
    conflicts = set()
    for row in rows(args):
        key = re.sub(r"\s+", " ", row["text"].strip()).casefold()
        if not key:
            continue
        if key in unique and str(unique[key]["label"]) != str(row["label"]):
            conflicts.add(key)
        unique.setdefault(key, row)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, delimiter="\t")
        writer.writeheader()
        writer.writerows(row for key, row in unique.items() if key not in conflicts)
    print(
        f"Wrote {len(unique) - len(conflicts)} rows; excluded {len(conflicts)} conflicts"
    )


if __name__ == "__main__":
    main()
