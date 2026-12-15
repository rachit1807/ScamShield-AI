# ScamShield AI

[![Open live demo](https://img.shields.io/badge/Live%20demo-Open%20ScamShield-4F46E5?style=for-the-badge&logo=vercel&logoColor=white)](https://scamshield-ai-murex-eight.vercel.app/)
[![OpenAPI docs](https://img.shields.io/badge/API-OpenAPI%20docs-007F74?style=for-the-badge&logo=fastapi&logoColor=white)](https://scamshield-ai-api-wqso.onrender.com/docs)

[**Live app**](https://scamshield-ai-murex-eight.vercel.app/) · [**API health**](https://scamshield-ai-api-wqso.onrender.com/api/health) · [**Local setup**](#start-on-your-mac) · [**Model results**](#data-and-model)

ScamShield AI checks suspicious messages, links and screenshots for common scam patterns in India. It shows a risk score, the signals that contributed to it, and next steps in English or Hindi.

## Tech stack

![React](https://img.shields.io/badge/React-087EA4?style=flat-square&logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-6D4AFF?style=flat-square&logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-087EA4?style=flat-square&logo=tailwindcss&logoColor=white)
![Python 3.11](https://img.shields.io/badge/Python%203.11-306998?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-007F74?style=flat-square&logo=fastapi&logoColor=white)
![Tesseract OCR](https://img.shields.io/badge/Tesseract-OCR-586277?style=flat-square)
![scikit-learn](https://img.shields.io/badge/scikit--learn-3277A8?style=flat-square&logo=scikitlearn&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-315D86?style=flat-square&logo=postgresql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-276487?style=flat-square&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-1375CC?style=flat-square&logo=docker&logoColor=white)
![Render](https://img.shields.io/badge/Render-202338?style=flat-square&logo=render&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-171717?style=flat-square&logo=vercel&logoColor=white)

| Component | Implementation |
| --- | --- |
| Web | React, Vite, Tailwind CSS, React Router and Recharts |
| API | Python 3.11, FastAPI, Pydantic and SQLAlchemy |
| Storage | SQLite for local development and PostgreSQL for hosting |
| Analysis | Rules, word and character TF-IDF, scikit-learn classification, offline URL checks and Tesseract OCR |
| Accounts | bcrypt passwords, JWT access tokens, rotating refresh tokens, private scan history and moderator access |

## Architecture

```mermaid
flowchart LR
    Web["React app · Vercel"] --> API["FastAPI · Render"]
    API --> Analysis["Rules, TF-IDF, and URL checks"]
    API --> OCR["Tesseract OCR"]
    API --> Database["PostgreSQL"]
    OCR --> Analysis
```

## Start on your Mac

Install Python 3.11 and Node.js 22.12 or later. Use the existing `.venv` if it belongs to this project. Run setup from the repository root.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
brew install tesseract tesseract-lang
tesseract --list-langs
```

Inter is self-hosted from the [official project](https://github.com/rsms/inter) under the SIL Open Font License included with the font.

The OCR language list should include both `eng` and `hin`. If the binary lives outside the API's PATH, set `TESSERACT_CMD` in `backend/.env` to its absolute path.

Run **Tasks: Run Task → ScamShield development** from the VS Code command palette. To run the processes manually, open two terminals from the repository root.

```sh
cd backend
../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```sh
cd frontend
npm run dev
```

Open [ScamShield AI](http://localhost:5173/), [OpenAPI documentation](http://127.0.0.1:8000/docs), or [API health](http://127.0.0.1:8000/api/health). SQLite creates `backend/scamshield.db` on first startup. To create a local moderator, run `../.venv/bin/python -m app.admin_cli YOUR_EMAIL` from `backend` and enter the password at its prompt.

### Verify it

```sh
(cd backend && REQUIRE_TESSERACT=1 ../.venv/bin/python -m pytest -q)
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
```

The Python suite covers English, Hindi and Romanised message patterns, URLs, upload validation, signed feedback, access boundaries and database-backed flows. The native OCR test requires both language packs when `REQUIRE_TESSERACT=1`. Without that flag it skips when Tesseract is unavailable.

## Data and model

![Horizontal bars show 97.62% accuracy, 96.88% scam precision, 100% scam recall and 98.41% scam F1. The dataset pie shows 154 scam and 56 safe examples.](docs/charts/model-overview.png)

| Held-out metric | Score |
| --- | ---: |
| Accuracy | 97.62% |
| Scam precision | 96.88% |
| Scam recall | 100.00% |
| Scam F1 | 98.41% |

| Actual class | Predicted safe | Predicted scam |
| --- | ---: | ---: |
| Safe | 10 | 1 |
| Scam | 0 | 31 |

The bundled dataset has 210 synthetic messages, including 154 scam examples and 56 safe examples. Calibrated Linear SVM was selected over logistic regression. The held-out split contains 42 messages. These results measure an experiment on synthetic data. Field accuracy remains unmeasured.

Run `.venv/bin/python ml/train.py` to reproduce the baseline, evaluation and artifact. See the [training data guide](ml/DATASETS.md) for public corpus imports, review workflows and the optional multilingual DistilBERT experiment.

## Screens

| Screen | Route |
| --- | --- |
| Home and quick scan | `/` |
| Message, link and screenshot analyzer | `/analyze` |
| Trending scams | `/trending` |
| Scam Library | `/library` |
| Spot the Scam quiz | `/quiz` |
| Sign in and registration | `/login`, `/register` |
| Dashboard | `/dashboard` |
| History and saved scan | `/history`, `/history/:id` |
| Profile | `/profile` |
| Administrator moderation | `/admin` |
| Privacy | `/privacy` |

## Privacy and operation

The URL scanner treats the submitted URL as text and does not connect to it. Guest submissions do not enter scan history. Signed-in users can view, export and delete their saved entries. Only reviewed community reports appear publicly. Use the synthetic examples for public demos. Remove personal details before submitting screenshots or sharing reports.

- [REST API reference](docs/API.md)
- [Deployment and smoke checklist](docs/DEPLOYMENT.md)
- [Five-minute demo, resume bullets, viva answers and future improvements](docs/HANDOVER.md)

## Author

Built with ❤️ by **[Rachit Tripathi](https://github.com/rachit1807)**.
