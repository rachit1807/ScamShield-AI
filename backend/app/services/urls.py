"""Offline URL inspection. This module has no network dependencies."""

import ipaddress
import re
from urllib.parse import urlsplit

BRANDS = {
    "sbi": ("sbi.co.in", "onlinesbi.sbi", "sbi.bank.in"),
    "hdfc": ("hdfcbank.com", "hdfc.bank.in"),
    "icici": ("icicibank.com", "icici.bank.in"),
    "paytm": ("paytm.com",),
    "phonepe": ("phonepe.com",),
    "googlepay": ("google.com", "googlepay.com"),
    "amazon": ("amazon.in", "amazon.com"),
    "flipkart": ("flipkart.com",),
    "indiapost": ("indiapost.gov.in",),
    "irctc": ("irctc.co.in",),
    "axisbank": ("axisbank.com", "axis.bank.in"),
    "uidai": ("uidai.gov.in",),
}
SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "is.gd",
    "cutt.ly",
    "rb.gy",
    "rebrand.ly",
    "goo.gl",
}
TLD = {"xyz", "top", "click", "zip", "sbs", "icu", "work", "cam", "buzz", "fit"}
COMPOUND = {
    "co.in",
    "gov.in",
    "ac.in",
    "org.in",
    "net.in",
    "bank.in",
    "co.uk",
    "com.au",
}
DOMAIN = re.compile(
    r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$"
)


def one_edit(a, b):
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        differences = [i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]]
        return len(differences) <= 1 or (
            len(differences) == 2
            and differences[1] == differences[0] + 1
            and a[differences[0] : differences[1] + 1]
            == b[differences[0] : differences[1] + 1][::-1]
        )
    longer, shorter = sorted((a, b), key=len, reverse=True)
    return any(longer[:i] + longer[i + 1 :] == shorter for i in range(len(longer)))


def inspect_url(value):
    if any(char.isspace() or ord(char) < 32 for char in value) or "\\" in value:
        raise ValueError("Enter a web URL without spaces or backslashes")
    try:
        parsed = urlsplit(value if "://" in value else "https://" + value)
        if parsed.scheme not in {"https", "http"} or not parsed.hostname:
            raise ValueError()
        host = parsed.hostname.rstrip(".").encode("idna").decode().lower()
        port = parsed.port
    except (UnicodeError, ValueError) as exc:
        raise ValueError("Enter a valid HTTP or HTTPS URL") from exc
    try:
        ipaddress.ip_address(host)
        ip_based = True
    except ValueError:
        ip_based = bool(
            re.fullmatch(
                r"(?:0x[0-9a-f]+|[0-9]+)(?:\.(?:0x[0-9a-f]+|[0-9]+)){0,3}", host
            )
        )
        if not ip_based and not DOMAIN.fullmatch(host):
            raise ValueError("Enter a valid public-style hostname or IP address")

    signals = []

    def add(condition, key, weight, en, hi):
        if condition:
            signals.append((key, weight, en, hi))

    parts = host.split(".")
    suffix = 2 if ".".join(parts[-2:]) in COMPOUND else 1
    root = ".".join(parts[-(suffix + 1) :])
    labels = parts[:-suffix] if not ip_based else []
    tokens = [token for label in labels for token in label.split("-") if token]
    brand = next(
        (
            name
            for name, domains in BRANDS.items()
            if not any(
                host == domain or host.endswith("." + domain) for domain in domains
            )
            and (
                name in tokens
                or (
                    len(name) >= 5
                    and any(name in label.replace("-", "") for label in labels)
                    or len(name) >= 5
                    and any(
                        one_edit(token.replace("rn", "m"), name) for token in tokens
                    )
                )
                or (
                    name == "sbi"
                    and any(
                        label.startswith(("sbi-", "sb1", "sbii")) for label in labels
                    )
                )
            )
        ),
        None,
    )
    add(
        brand,
        "brand",
        54,
        f"The hostname resembles {brand} but is outside the configured official domains.",
        f"होस्टनाम {brand} जैसा है, पर सूचीबद्ध आधिकारिक डोमेन से अलग है।",
    )
    add(
        ip_based,
        "ip",
        40,
        "The destination uses an IP address rather than a domain.",
        "पते में डोमेन की जगह आईपी है।",
    )
    add(
        root in SHORTENERS,
        "shortener",
        41,
        "A URL shortener hides the final destination.",
        "छोटे लिंक से अंतिम पता दिखाई नहीं देता।",
    )
    add(
        parsed.username is not None,
        "userinfo",
        45,
        "Text before @ can disguise the actual hostname.",
        "@ से पहले का हिस्सा असली होस्टनाम छिपा सकता है।",
    )
    add(
        parsed.scheme == "http",
        "http",
        22,
        "The address specifies HTTP without encryption.",
        "पते में बिना एन्क्रिप्शन वाला HTTP है।",
    )
    add(
        "://" not in value,
        "scheme",
        5,
        "No scheme was provided, so HTTPS could not be confirmed.",
        "प्रोटोकॉल नहीं दिया गया, इसलिए HTTPS की पुष्टि नहीं है।",
    )
    add(
        parts[-1] in TLD and not ip_based,
        "tld",
        16,
        "The domain ending adds a weak risk signal.",
        "डोमेन का अंतिम हिस्सा एक हल्का जोखिम संकेत है।",
    )
    add(
        not ip_based and len(parts) > suffix + 3,
        "subdomains",
        14,
        "Many subdomains make the real domain harder to recognise.",
        "कई सबडोमेन होने से मुख्य डोमेन पहचानना कठिन है।",
    )
    add(
        "xn--" in host,
        "idn",
        23,
        "International characters may resemble letters from another domain.",
        "अंतरराष्ट्रीय अक्षर किसी अन्य डोमेन के अक्षरों जैसे दिख सकते हैं।",
    )
    add(
        port not in {None, 80, 443},
        "port",
        10,
        "The address uses an unusual web port.",
        "पता एक असामान्य वेब पोर्ट इस्तेमाल करता है।",
    )
    add(
        value.count("%") >= 3 or host.count("-") >= 3,
        "obfuscation",
        15,
        "Repeated encoding or hyphens make the URL harder to read.",
        "बार-बार एन्कोडिंग या हाइफ़न से पता पढ़ना कठिन है।",
    )
    tokens = re.split(r"[-.]", root)
    age_clue = (
        sum(
            token in {"verify", "secure", "update", "kyc", "login", "claim", "refund"}
            for token in tokens
        )
        >= 2
    )
    add(
        age_clue,
        "campaign",
        17,
        "The domain looks campaign-specific. Its registration date was not checked.",
        "डोमेन किसी अभियान के लिए बना लग सकता है। पंजीकरण की तारीख जांची नहीं गई।",
    )
    return host, signals
