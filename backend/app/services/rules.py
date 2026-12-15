import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Signal:
    key: str
    weight: int
    expression: str
    en: str
    hi: str


URL_PATTERN = re.compile(r"https?://[^\s<>]+|www\.[^\s<>]+", re.I)
PROTECTIVE = re.compile(
    r"never (?:ask|share|disclose)|do not (?:share|disclose)|don.t share|कभी साझा न|न बताएं|मत बताओ",
    re.I,
)
SIGNALS = [
    Signal(
        "credentials",
        53,
        r"(?:send|share|forward|submit|tell|enter|text|verify|needs?|asks? for|requires?)\b[^.!?\n]{0,48}\b(?:otp|pin|cvv|password|code|credentials)\b|(?:ओटीपी|पिन|पासवर्ड)\s*(?:भेजें|भेजो|बताएं|डालें)|\botp batao",
        "It asks for a security code, PIN or password.",
        "संदेश में सुरक्षा कोड, पिन या पासवर्ड मांगा गया है।",
    ),
    Signal(
        "threat",
        29,
        r"\b(?:arrest|blocked|suspended|disconnected|freeze|deactivated|seized|shame|account freeze)\b|काट दी|कट जाएगी|गिरफ्तारी|खाता बंद|warna arrest|kat jayegi",
        "A threat pressures you to act before checking.",
        "धमकी देकर जांचने से पहले कार्रवाई का दबाव बनाया गया है।",
    ),
    Signal(
        "urgency",
        19,
        r"\b(?:urgent|immediately|right now|today|tonight|within (?:\d+|an|one) (?:minutes?|hours?)|last day|final call|abhi)\b|अभी|तुरंत",
        "The deadline gives you little time to verify.",
        "जल्दी करने को कहा गया है ताकि आपको जांचने का समय कम मिले।",
    ),
    Signal(
        "payment",
        37,
        r"\b(?:pay|send|transfer|deposit|enter|approve|accept|recharge)\b[^.!?\n]{0,52}(?:fee|money|charge|deposit|penalty|tax|upi|wallet|₹|amount|rs\b|request)|(?:शुल्क|पैसे|भुगतान|कर्ज)[^।\n]{0,24}(?:भेजें|दें|करें|चुकाएं)|(?:fee|paise) (?:abhi )?bhejo",
        "It asks for money, a fee or a payment approval.",
        "पैसे, शुल्क या भुगतान की मंजूरी मांगी गई है।",
    ),
    Signal(
        "remote",
        55,
        r"\b(?:anydesk|teamviewer|remote access|remote control|screen shar(?:e|ing)|install (?:this|the support) (?:app|apk))\b|स्क्रीन शेयर|रिमोट एक्सेस",
        "Remote access or screen sharing may expose your accounts.",
        "रिमोट एक्सेस या स्क्रीन शेयर करने से खातों की जानकारी दिख सकती है।",
    ),
    Signal(
        "reward",
        25,
        r"\b(?:guaranteed (?:returns?|profits?|daily profit)|double your|you won|won a lottery|lucky draw|jackpot|easy income|without an interview)\b|गारंटीड मुनाफे|लॉटरी जीती",
        "It promises a prize, job or return without ordinary checks.",
        "आम जांच-पड़ताल के बिना इनाम, नौकरी या मुनाफे का वादा किया गया है।",
    ),
    Signal(
        "authority",
        13,
        r"\b(?:bank officer|customs officer|recovery (?:agent|officer)|police case|court notice|legal officer|compliance|customer care)\b|कस्टम शुल्क|digital arrest",
        "The sender claims authority that you should verify independently.",
        "भेजने वाले के पद या संस्था की पुष्टि अलग से करें।",
    ),
    Signal(
        "link",
        10,
        URL_PATTERN.pattern,
        "The message includes a link with an unverified destination.",
        "संदेश में लिंक है। उसके पते की पुष्टि नहीं हुई है।",
    ),
    Signal(
        "language",
        8,
        r"\b(?:kindly revert|do the needful|dear customer your|verify immediately|congratulation dear)\b",
        "The generic wording adds a small warning signal in this context.",
        "इस संदर्भ में सामान्य और अस्पष्ट भाषा एक छोटा चेतावनी संकेत है।",
    ),
]

CATEGORIES = {
    "Fake KYC / bank": r"\b(?:(?:re-?)?kyc|passbook|net banking|savings account|bank profile|sbi account|hdfc account|icici account)\b|केवाईसी",
    "UPI / payment request": r"\b(?:upi collect|upi pin|scan (?:my|this|the|a) qr|payment request|paytm cashback|phonepe refund)\b|क्यूआर",
    "Lottery / prize": r"\b(?:lottery|lucky draw|raffle|jackpot|giveaway winner|scratch card|claim your (?:free|prize)|kbc)\b|लॉटरी|इनाम",
    "Fake job offer": r"\b(?:job|recruiter|interview fee|appointment letter|vacancy|task wallet|hotel reviews|offer letter|paid task)\b|नौकरी",
    "Courier / customs": r"\b(?:parcel|customs|india post|fedex|redelivery|package|courier)\b|पार्सल|कस्टम",
    "Electricity / utility bill": r"\b(?:electricity|water bill|gas service|power board|meter|bijli|utility)\b|बिजली",
    "Loan app threat": r"\b(?:loan|repay|repayment|recovery agent)\b|कर्ज",
    "Tech support": r"\b(?:anydesk|teamviewer|remote access|remote control|virus|antivirus|tech support|screen shar(?:e|ing)|microsoft support)\b|रिमोट",
    "Romance / investment": r"\b(?:investment|crypto|guaranteed (?:returns|profit)|i love you|trading|broker|stock tip|private telegram)\b|निवेश|मुनाफे",
    "Phishing": r"\b(?:mailbox|credentials|password|digilocker|sign in|login page|inbox|cloud photos)\b|पासवर्ड",
    "Other": r"\b(?:digital arrest|police case|court notice|sim will|subsidy|ration card|safe account|challan)\b|गिरफ्तारी",
}
CATEGORY_PATTERNS = {key: re.compile(value, re.I) for key, value in CATEGORIES.items()}
PATTERNS = [(signal, re.compile(signal.expression, re.I)) for signal in SIGNALS]


def classify(text, active):
    if "remote" in active and CATEGORY_PATTERNS["Tech support"].search(text):
        return "Tech support"
    for category, pattern in CATEGORY_PATTERNS.items():
        if pattern.search(text):
            return category
    return "Other"


def inspect_message(text, unknown_sender=False):
    active = []
    flags = []
    protective = bool(PROTECTIVE.search(text))
    for signal, pattern in PATTERNS:
        for match in pattern.finditer(text):
            prefix = text[max(0, match.start() - 35) : match.start()]
            if signal.key == "credentials" and (
                PROTECTIVE.search(prefix + match.group())
                or re.search(r"(?:never|do not|don.t)\s*$", prefix, re.I)
            ):
                continue
            if signal.key == "threat" and re.search(
                r"\b(?:stop|avoid|prevent|cancel|to|from)\s*$", prefix, re.I
            ):
                if match.group().lower() in {"blocked", "disconnected"}:
                    continue
            if signal not in active:
                active.append(signal)
            if len(flags) < 160:
                flags.append(
                    {
                        "start": match.start(),
                        "end": match.end(),
                        "key": signal.key,
                        "weight": signal.weight,
                    }
                )
    if unknown_sender:
        active.append(
            Signal(
                "sender",
                10,
                "",
                "You marked this sender as unknown.",
                "आपने भेजने वाले को अज्ञात बताया है।",
            )
        )
    weight = sum(item.weight for item in active)
    if protective and not any(item.weight >= 25 for item in active):
        weight = min(weight, 8)
    return min(100, weight), active, flags, protective
