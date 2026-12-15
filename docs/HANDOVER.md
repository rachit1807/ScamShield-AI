# ScamShield AI project handover

## Five-minute demo

| Time | Screen | What to show |
| --- | --- | --- |
| 0:00–0:35 | Home | Explain the problem using an unexpected account-freeze message. Show that a guest can scan without creating an account. |
| 0:35–1:25 | Message analyzer | Use **Fake KYC alert**. Show the verdict, highlighted wording, score breakdown and next steps. Switch the result language to Hindi. |
| 1:25–2:05 | Link analyzer | Compare `https://example.com` with the synthetic `https://sbi-kyc-update.xyz` as text in the scanner. Explain why unfamiliar hostnames and lookalikes matter. |
| 2:05–2:50 | Screenshot analyzer | Upload a synthetic screenshot with large, readable text. Show the OCR transcript, edit it and re-analyze. |
| 2:50–3:45 | Dashboard and history | Sign into a demo account, run a scan, find it in History, export CSV and show the delete control. |
| 3:45–4:25 | Education and moderation | Open the scam library and answer a quiz item. Use a preapproved synthetic report to demonstrate community trends. |
| 4:25–5:00 | Architecture and evaluation | Explain the React → FastAPI → model and rules flow. Show the holdout metrics and acknowledge the dataset's size and false positives. |

Use the [synthetic bilingual screenshot](scamshield-ocr-demo.png) for OCR. Use an isolated demo account and test the screenshot flow before the presentation.

## Resume bullets

- Built an India-focused scam analysis app with React, FastAPI, scikit-learn and Tesseract, supporting text, URL and screenshot scans with bilingual explanations.
- Implemented offline hostname inspection, explainable risk scoring, JWT-based authentication, private scan history, CSV exports and moderated community reporting.
- Compared TF-IDF logistic regression with calibrated Linear SVM and measured 0.984 scam-class F1 on a 42-message synthetic holdout, with the dataset limitations reported alongside the metrics.

## Viva and interview questions

**Why use both rules and machine learning?** Rules expose specific behaviors such as an OTP request or an account-freeze threat. TF-IDF classification gives a second signal for wording that does not exactly match a rule. The score breakdown shows their contributions.

**Why use word and character n-grams?** Word features retain recognizable phrases. Character features provide limited tolerance for spelling variation, spacing and transliteration. Reliable multilingual performance still needs data for each language.

**Why inspect URLs offline?** Offline inspection avoids contacting a submitted destination. It can check structural and hostname signals, but it cannot observe page content, redirects or live registration records.

**What happens to a screenshot?** The API validates the file and enforces size and image limits. Tesseract reads text with English and Hindi packs. The extracted text goes to the same message analysis pipeline. Signed-in users can see the stored text in their private history.

**Is the risk score a probability?** It is a heuristic score assembled from weighted rules, classifier evidence and context. It helps explain a verdict. The training experiment does not establish real-world calibration.

**Why use separate training, validation and test data?** Training fits the parameters, validation picks a model, and the held-out sample estimates performance after selection. The synthetic dataset has few safe holdout examples, so the false-positive estimate is uncertain.

**How are accounts and community reports protected?** Passwords use bcrypt. Access tokens are short lived, refresh tokens rotate, and private scan routes check record ownership. The server sanitizes submitted report text and requires moderation before it appears in community trends.

**Why SQLite locally and PostgreSQL on Render?** SQLite keeps local setup simple. PostgreSQL stores app data independently of the container and suits concurrent web requests. The production environment requires PostgreSQL and an explicit HTTPS web origin.

## Future improvements

- Collect consented, redacted real examples with independent labels and split related scam campaigns across evaluation folds.
- Measure false positives separately for English, Hindi and Romanised Hindi. Calibrate scores on representative data.
- Improve OCR for blurry screenshots and mixed scripts, and track recognition errors.
- Add controlled data retention, migration tooling, shared rate limiting, and provider monitoring before sustained public use.
- Evaluate the experimental multilingual DistilBERT model against the same held-out data before considering a runtime switch.
