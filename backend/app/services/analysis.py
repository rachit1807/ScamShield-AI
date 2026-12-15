from ..ml.inference import probability
from .rules import URL_PATTERN, classify, inspect_message
from .urls import inspect_url

ACTIONS = {
    "en": {
        "avoid": "Avoid tapping links or opening attachments from this sender.",
        "otp": "Keep your OTP, PIN, passwords and screen private.",
        "bank": "Verify the request through the official app or a phone number you already trust.",
        "report": "Block the sender. If you lost money, contact your bank, call 1930 promptly and report at cybercrime.gov.in.",
        "safe": "Check unexpected requests through a channel you already trust.",
    },
    "hi": {
        "avoid": "भेजने वाले के लिंक या अटैचमेंट न खोलें।",
        "otp": "ओटीपी, पिन, पासवर्ड या स्क्रीन साझा न करें।",
        "bank": "आधिकारिक ऐप या पहले से भरोसेमंद नंबर से अनुरोध की पुष्टि करें।",
        "report": "भेजने वाले को ब्लॉक करें। पैसे गए हों तो अपने बैंक से संपर्क करें, तुरंत 1930 पर कॉल करें और cybercrime.gov.in पर रिपोर्ट करें।",
        "safe": "अनजान या अचानक आए अनुरोध की पुष्टि भरोसेमंद माध्यम से करें।",
    },
}
CONTEXT = {
    "en": {
        "safe": "The scan found few strong warning signs. A low score cannot verify the sender.",
        "ml": "The language model compares wording with the training examples.",
        "check": "Scans cannot independently confirm the sender’s identity or intent.",
        "url": "The link was inspected as text. Registration age and page content are unknown.",
        "protective": "The message appears to advise protecting account information.",
    },
    "hi": {
        "safe": "स्कैन में मजबूत चेतावनी संकेत कम मिले। कम स्कोर से भेजने वाले की पुष्टि नहीं होती।",
        "ml": "भाषा मॉडल शब्दों की तुलना प्रशिक्षण उदाहरणों से करता है।",
        "check": "स्कैन भेजने वाले की पहचान या इरादे की स्वतंत्र पुष्टि नहीं कर सकता।",
        "url": "लिंक केवल टेक्स्ट के रूप में जांचा गया। पंजीकरण की उम्र और पेज की सामग्री अज्ञात हैं।",
        "protective": "संदेश खाते की जानकारी सुरक्षित रखने की सलाह देता है।",
    },
}


def verdict(score):
    return "Dangerous" if score >= 65 else "Suspicious" if score >= 34 else "Safe"


def build(score, category, breakdown, reasons, **extra):
    outcome = verdict(score)
    actions = {
        lang: (
            [values["safe"], values["otp"]]
            if outcome == "Safe"
            else [values[key] for key in ("avoid", "otp", "bank", "report")]
        )
        for lang, values in ACTIONS.items()
    }
    return {
        "score": score,
        "verdict": outcome,
        "category": "Safe" if outcome == "Safe" else category,
        "breakdown": breakdown,
        "reasons": reasons,
        "actions": actions,
        **extra,
    }


def message(text, unknown_sender=False):
    weight, signals, flags, protective = inspect_message(text, unknown_sender)
    link_points = 0
    for match in URL_PATTERN.finditer(text):
        try:
            _, url_signals = inspect_url(match.group().rstrip(".,);]"))
            link_points = max(
                link_points, min(28, sum(item[1] for item in url_signals) // 3)
            )
        except ValueError:
            continue
    probability_value = probability(text)
    rule_points = round(min(weight, 100) * 0.72)
    ml_points = round(28 * probability_value) if probability_value is not None else 0
    strong = any(signal.weight >= 50 for signal in signals)
    if protective and weight <= 8 and link_points == 0:
        ml_points = min(ml_points, 8)
    interaction = (
        min(max(65 - rule_points - ml_points, 0), 27)
        if strong and (weight >= 72 or link_points >= 16)
        else 0
    )
    link_points = min(link_points + interaction, 100 - rule_points - ml_points)
    score = rule_points + ml_points + link_points
    ordered = sorted(signals, key=lambda signal: -signal.weight)
    reasons = {}
    for lang, context in CONTEXT.items():
        details = [getattr(signal, lang) for signal in ordered[:4]]
        if not details:
            details.append(context["protective"] if protective else context["safe"])
        if probability_value is not None and len(details) < 4:
            details.append(context["ml"])
        details.append(context["check"])
        if len(details) == 2:
            details.insert(1, context["safe"])
        reasons[lang] = details
    return build(
        score,
        classify(text, {signal.key for signal in signals}),
        {"rules": rule_points, "model": ml_points, "context": link_points},
        reasons,
        text=text,
        flags=flags,
        model_probability=probability_value,
    )


def url(value):
    host, signals = inspect_url(value)
    ordered = sorted(signals, key=lambda signal: -signal[1])
    score = min(100, sum(signal[1] for signal in signals))
    reasons = {}
    for lang, context in CONTEXT.items():
        details = [item[2 if lang == "en" else 3] for item in ordered[:4]]
        if not details:
            details.append(context["safe"])
        if len(details) == 1:
            details.append(context["check"])
        details.append(context["url"])
        reasons[lang] = details
    return build(
        score,
        (
            "Phishing"
            if any(item[0] in {"brand", "userinfo", "idn"} for item in signals)
            else "Other"
        ),
        {"rules": score, "model": 0, "context": 0},
        reasons,
        text=value,
        flags=[],
        model_probability=None,
        hostname=host,
        domain_age="unknown",
    )
