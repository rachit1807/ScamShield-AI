# ScamShield AI API

Local base URL is `http://127.0.0.1:8000/api`. The FastAPI service publishes [Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc) and [OpenAPI JSON](http://127.0.0.1:8000/openapi.json).

Set `Content-Type: application/json` for JSON requests. Use `Authorization: Bearer <access_token>` on account routes and optionally on scan and feedback routes. Screenshot upload uses multipart. Dates in API responses and filters use UTC. Private API responses have `Cache-Control: no-store`.

## Routes

| Method and route | Access | Request and result |
| --- | --- | --- |
| GET `/health` | Public | Service, database and model readiness |
| POST `/auth/register` | Public | `name`, `email`, `password`. Returns tokens and user profile |
| POST `/auth/login` | Public | `email`, `password`. Returns tokens and user profile |
| POST `/auth/refresh` | Refresh token | `refresh_token`. Rotates it and returns a new access token |
| POST `/auth/logout` | Refresh token | `refresh_token`. Revokes its login session |
| GET `/auth/profile` | Account | Current profile with `admin` flag |
| POST `/analyze/message` | Optional account | `text`, optional `unknown_sender` and `language` |
| POST `/analyze/url` | Optional account | `url`, optional `language`. Performs offline URL checks |
| POST `/analyze/screenshot` | Optional account | Multipart `file`, optional `language`. Returns OCR text and message analysis |
| GET `/history` | Account | Filters `q`, `verdict`, `category`, `start`, `end`, `limit`, `offset` |
| GET `/history/export` | Account | Same filters except pagination. Downloads up to 10,000 rows |
| GET `/history/{scan_id}` | Owner | Full saved result and a fresh feedback/report token |
| PATCH `/history/{scan_id}` | Owner | `text`, optional `unknown_sender` and `language`. Re-analyzes and updates the existing entry |
| DELETE `/history/{scan_id}` | Owner | Deletes the result and its linked feedback |
| GET `/dashboard` | Account | Counts, recent scans and 30 days of UTC activity and risk scores |
| POST `/feedback` | Result holder | `token`, exact original `text`, and Boolean `correct` |
| POST `/community/reports` | Account | `token` and exact original `text` from a flagged scan. Queues a redacted report |
| GET `/community/trending` | Public | Approved patterns only. Optional `category`, `limit`, `offset` |
| POST `/community/trending/{pattern}/vote` | Account | One confirmation per account and pattern, idempotent |
| GET `/library` | Public | Scam examples and guidance |
| GET `/quiz` | Public | Question IDs and choices |
| POST `/quiz/{question_id}/answer?choice=1` | Public | Checks a zero-based choice and returns an explanation |
| GET `/admin/stats` | Moderator | Aggregate user, scan, report and feedback counts |
| GET `/admin/reports` | Moderator | Optional `status` and `offset`; 50 reports per page |
| PATCH `/admin/reports/{report_id}` | Moderator | Status `approved`, `rejected` or `pending` |
| GET `/admin/scans` | Moderator | Redacted scan previews, optional `offset`; 30 scans per page |
| POST `/admin/scans/{scan_id}/wrong` | Moderator | Records an incorrect prediction for review |
| GET `/admin/feedback/export` | Moderator | Downloads up to 10,000 redacted feedback rows with a blank review-label column |

## Examples

### Analyze a message as a guest

```sh
curl -sS http://127.0.0.1:8000/api/analyze/message \
  -H 'Content-Type: application/json' \
  -d '{"text":"SBI account blocked today. Update KYC and send your OTP now.","language":"hi"}'
```

The JSON response includes `verdict`, `score`, `category`, `text`, `kind`, `language`, `reasons`, `actions`, `flags`, `breakdown`, `model_probability`, `scan_id` and `token`. Reasons and actions have both `en` and `hi` keys. A guest response has `scan_id: null`. A signed-in scan creates a private history entry.

The excerpt below shows the response structure. The score comes from the active model and rules.

```json
{
  "verdict": "Dangerous",
  "category": "Fake KYC / bank",
  "scan_id": null,
  "language": "hi",
  "kind": "message"
}
```

Flags use zero-based Unicode code-point offsets, with inclusive `start` and exclusive `end`. Breakdown keys `rules`, `model` and `context` add up to the displayed `score`. The model value is its contribution in points. URL responses also include `hostname` and `domain_age: "unknown"`.

### Upload a screenshot

```sh
curl -sS http://127.0.0.1:8000/api/analyze/screenshot \
  -F 'file=@demo.png;type=image/png' \
  -F 'language=hi'
```

Supported image types are PNG, JPEG and WebP. The maximum file size is 5 MiB and the maximum decoded resolution is 18 megapixels. Enter edited text into the message endpoint or update a saved result with the history endpoint.

### Save feedback from a result

Send the result's signed token and original text together. Tokens expire after two hours and are tied to the original input and account scope.

```json
{
  "token": "signed_token_from_the_result",
  "text": "SBI account blocked today. Update KYC and send your OTP now.",
  "correct": false
}
```

A successful feedback update returns HTTP 204. Authenticated write requests, result refresh and profile access have separate paths. Access tokens last at most 15 minutes and sessions last at most seven days. Logout revokes both the current access path and the refresh session.

## Errors

| Status | Meaning |
| --- | --- |
| 401 | Missing, expired or invalid credentials |
| 403 | Action requires a moderator, or result proof has the wrong scope |
| 404 | Resource unavailable to the caller |
| 409 | Duplicate report or account, stale result, or write conflict |
| 413 | Request or decoded image exceeds a limit |
| 415 | Unsupported or invalid image |
| 422 | Invalid input, invalid URL, empty OCR transcript or unavailable operation for that verdict |
| 429 | Too many requests or OCR concurrency reached |
| 503 | OCR is unavailable or language data are missing |

Error bodies contain a `detail` string or a list of input validation entries. Rate limits apply per process and request group.
