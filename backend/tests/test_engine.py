import pytest

from app.services import analysis
from app.services.privacy import csv_content, sanitize
from app.services.urls import inspect_url


CASES = [
    (
        "Verify your mailbox password immediately or access will be suspended.",
        "Phishing",
        "Dangerous",
    ),
    ("Sign in to confirm your login details.", "Safe", "Safe"),
    (
        "SBI account blocked today. Update KYC and send your OTP now.",
        "Fake KYC / bank",
        "Dangerous",
    ),
    ("Send your card PIN for bank KYC.", "Fake KYC / bank", "Dangerous"),
    (
        "Approve the UPI collect request and enter your UPI PIN to receive your refund.",
        "UPI / payment request",
        "Dangerous",
    ),
    (
        "Approve the UPI collect request to receive your refund.",
        "UPI / payment request",
        "Suspicious",
    ),
    (
        "You won a lottery! Pay a processing fee to claim your prize.",
        "Lottery / prize",
        "Dangerous",
    ),
    (
        "Lucky draw jackpot. Pay a release fee immediately.",
        "Lottery / prize",
        "Dangerous",
    ),
    (
        "Job confirmed without an interview. Pay a registration fee today.",
        "Fake job offer",
        "Dangerous",
    ),
    (
        "Pay a registration fee to activate your job offer.",
        "Fake job offer",
        "Suspicious",
    ),
    (
        "Your parcel is being held. Pay a customs fee now.",
        "Courier / customs",
        "Suspicious",
    ),
    (
        "Enter your card PIN to pay the customs fee today.",
        "Courier / customs",
        "Dangerous",
    ),
    (
        "Your electricity will be disconnected tonight. Pay the bill through this UPI ID.",
        "Electricity / utility bill",
        "Dangerous",
    ),
    (
        "Electricity bill verification requires your bank OTP.",
        "Electricity / utility bill",
        "Dangerous",
    ),
    (
        "Repay the loan now or the recovery agent will shame your family unless you pay a fee.",
        "Loan app threat",
        "Dangerous",
    ),
    (
        "Loan processing fee due. Pay a deposit to release it.",
        "Loan app threat",
        "Suspicious",
    ),
    (
        "Your computer is infected. Install AnyDesk and share the access code.",
        "Tech support",
        "Dangerous",
    ),
    (
        "The tech support agent asks for your remote access code.",
        "Tech support",
        "Dangerous",
    ),
    (
        "Send a crypto investment deposit for guaranteed returns immediately.",
        "Romance / investment",
        "Dangerous",
    ),
    (
        "Our trading group promises guaranteed returns. Pay a fee to join.",
        "Romance / investment",
        "Dangerous",
    ),
    (
        "Police case against you. Transfer a security deposit today or face arrest.",
        "Other",
        "Dangerous",
    ),
    ("Digital arrest notice. Pay a deposit immediately.", "Other", "Dangerous"),
    ("Your sign-in code is 123456. Do not share it with anyone.", "Safe", "Safe"),
    ("Please bring a notebook for the practical class.", "Safe", "Safe"),
    ("आपने लॉटरी जीती है। इनाम के लिए शुल्क दें।", "Lottery / prize", "Dangerous"),
    ("खाता बंद होगा। केवाईसी के लिए अपना ओटीपी भेजें।", "Fake KYC / bank", "Dangerous"),
    ("Your electricity payment was received.", "Safe", "Safe"),
    ("Your bank will never ask you to share your OTP over a call.", "Safe", "Safe"),
]


@pytest.mark.parametrize("message,category,verdict", CASES)
def test_message_regression(message, category, verdict):
    outcome = analysis.message(message)
    assert (outcome["verdict"], outcome["category"]) == (verdict, category)
    assert outcome["score"] == sum(outcome["breakdown"].values())
    assert 0 <= outcome["score"] <= 100
    assert 3 <= len(outcome["reasons"]["en"]) <= 5
    assert all(message[flag["start"] : flag["end"]] for flag in outcome["flags"])


@pytest.mark.parametrize(
    "url,signal",
    [
        ("https://sbi-kyc-update.xyz", "brand"),
        ("https://paytrn-login.example", "brand"),
        ("https://bit.ly/example", "shortener"),
        ("http://192.0.2.17/path", "ip"),
        ("https://0x7f000001/", "ip"),
        ("https://[2001:db8::20]:8443/", "ip"),
        ("https://hdfcbank.com@fake.example", "userinfo"),
        ("https://a.b.c.d.example.xyz", "subdomains"),
        ("https://аmazon.example", "idn"),
    ],
)
def test_url_signals(url, signal):
    _, flags = inspect_url(url)
    assert signal in {flag[0] for flag in flags}
    assert analysis.url(url)["domain_age"] == "unknown"


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "ftp://host.example",
        "https://a b.example",
        "http:///",
        "https://-bad.example",
    ],
)
def test_reject_invalid_urls(url):
    with pytest.raises(ValueError):
        inspect_url(url)


def test_known_bank_subdomain_and_redaction():
    assert analysis.url("https://retail.onlinesbi.sbi")["score"] == 0
    value = sanitize(
        "Dear Riya Sharma, call +91 98765 43210 or email riya@example.org, account 445502354124."
    )
    assert all(item not in value for item in ("Riya", "98765", "riya@", "445502354124"))
    assert "'=SUM(A1:A2)" in csv_content(["text"], [["=SUM(A1:A2)"]])
