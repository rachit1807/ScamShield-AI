# Deploy ScamShield AI

The academic demo uses a Vercel Hobby frontend, a Render Free Docker web service and Render Free PostgreSQL in the same region. Use a Git repository containing the project source and committed model artifact. Keep your local SQLite database and environment files out of Git.

## Verify the container locally

Use Docker with the Compose plugin. Choose a fresh local password using URL-safe letters and digits.

```sh
export COMPOSE_DB_PASSWORD="$(openssl rand -hex 24)"
docker compose up --build -d
curl --fail http://127.0.0.1:8000/api/health
docker compose exec -T api tesseract --list-langs
```

The Compose API exposes only local port 8000. PostgreSQL remains on the Docker network. Start the frontend normally on port 5173. Stop the stack with `docker compose down`. Its named volume retains local demo data. Use the same database password when restarting that volume.

## Deploy on Vercel and Render

1. In Vercel, import the repository into your Hobby account. Set **Root Directory** to `frontend`, use Vite and Node.js 24, and choose a project name. Copy its assigned production HTTPS origin. An initial frontend build can establish the domain before the API is published.
2. In the Render workspace, create a Blueprint from the repository's `render.yaml`. Set `CORS_ORIGINS` to the Vercel production origin without a trailing slash. The Blueprint generates a signing secret, creates PostgreSQL with its public connections disabled and passes its internal connection string to the API. Verify that both resources read **Free** before applying.
3. Wait until the API is healthy. Copy its assigned HTTPS origin and add the `/api` suffix. Set this as production `VITE_API_URL` in Vercel and redeploy. Vite reads this configuration at build time. Use the production domain for the public demo.
4. Test a direct reload at `/analyze`, run the checklist below, then share the verified Vercel URL. Use the Vercel production origin when testing API CORS.

For a privately hosted staging setup, use a separate database and distinct signing secret. Render Free PostgreSQL expires after 30 days and the Free web service can spin down. Plan around those limits for an academic presentation. Keep credentials in provider environment settings.

## Create the first hosted moderator

If you need a moderator on Render Free, add `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` in the API service's environment settings. Use an email that has never signed up on this deployment and a unique password of at least 12 characters. On startup, the API creates the moderator with a bcrypt hash. It does not promote an existing member account. Sign in to verify the Admin link, then remove both bootstrap variables and redeploy. The moderator stays in PostgreSQL.

## Post-deployment checklist

- [ ] The Render HTTPS endpoint `/api/health` returns `{"status":"ok","model_loaded":true}`.
- [ ] The Vercel home page loads, and a direct reload of `/analyze?mode=url` works.
- [ ] The browser can submit an example message and an `example.com` link from the production web origin.
- [ ] A synthetic screenshot yields extracted text and a verdict. Repeat with Hindi for the second pack.
- [ ] A disposable account can sign in, scan, view its history, export CSV and delete the test entry.
- [ ] A guest scan remains available without creating a history entry.
- [ ] A report is invisible to the public before approval. Verify moderator actions against disposable data.
- [ ] Re-open the app after a service restart and verify a test account still works through PostgreSQL.
- [ ] The public site and API use HTTPS, and provider logs show a healthy deployment without credentials or submitted scan text.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Frontend shows an unexpected API response | Verify `VITE_API_URL` includes `/api` and redeploy the frontend. |
| Browser reports CORS errors | Set the exact web origin in Render, redeploy and retry from the production domain. |
| Render health stays down | Check build logs, `APP_ENV`, PostgreSQL and the writable service port. Confirm the model artifact is tracked. |
| Screenshot returns 503 | Run `tesseract --list-langs` in the API environment and verify both `eng` and `hin`. |
| First request is slow | Open the health endpoint before a demo to give the free service time to wake up. |

Provider references

- [Render free-tier limits](https://render.com/docs/free)
- [Render Blueprint reference](https://render.com/docs/blueprint-spec)
- [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite)
- [Vercel Hobby plan](https://vercel.com/docs/plans/hobby)
