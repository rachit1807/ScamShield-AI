import csv
import io
import re

URL = re.compile(
    r"(?:https?://|www\.)\S+|\b(?:[\w-]+\.)+(?:com|in|org|net|xyz|top|click|io|ly)\b(?:/\S*)?",
    re.I,
)
EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[\w-]+", re.I)
NUMBERS = re.compile(r"(?<!\w)(?:\+?\d[\d .()/-]{4,}\d|\d{4,})(?!\w)")
UPI = re.compile(r"(?<!\w)[\w.-]+@[\w.-]+")
IDS = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b|\b[A-Z]{4}0[A-Z0-9]{6}\b", re.I)
NAME = re.compile(
    r"(?i:\b(?:dear|hello|hi|mr\.?|mrs\.?|ms\.?|name\s*[:=]|i am|my name is)\s+)(?:[A-Z][\w'’-]+(?:[ \t]+(?!(?:Your|You|The|We|This)\b)[A-Z][\w'’-]+){0,3})"
)
HINDI_NAME = re.compile(
    r"(?:प्रिय|श्री|श्रीमती|मेरा नाम|नाम\s*[:=])\s+[\u0900-\u097f]+(?:[ \t]+[\u0900-\u097f]+){0,2}"
)
PROPER = re.compile(r"(?<!\w)[A-Z][a-z'’-]+(?:[ \t]+[A-Z][a-z'’-]+){1,3}\b")
PERSON_FIELD = re.compile(
    r"(?im)^\s*(?:name|full name|sender|recipient|contact person|नाम)\s*[:=]\s*[^\n]+"
)
GREETING = re.compile(
    r"(?i)\b(?:dear|hello|hi|mr\.|mrs\.|ms\.)\s+[^\n,!?.:]{1,60}(?=[,!?.:]|$)"
)


def sanitize(text):
    for pattern, replacement in (
        (EMAIL, "[email]"),
        (URL, "[link]"),
        (UPI, "[payment ID]"),
        (IDS, "[ID]"),
        (NUMBERS, "[number]"),
        (PERSON_FIELD, "[name]"),
        (NAME, "[name]"),
        (HINDI_NAME, "[name]"),
        (GREETING, "[name]"),
        (PROPER, "[name]"),
    ):
        text = pattern.sub(replacement, text)
    return text.strip()


def csv_content(headers, rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(
            (
                "'" + item
                if isinstance(item, str)
                and item.lstrip().startswith(("=", "+", "-", "@"))
                else item
            )
            for item in row
        )
    return output.getvalue()
