# Aegis React dashboard

Week 7 adds the lazy `/monitoring` route, explicit capture/replay controls, session/flow evidence and visible-only polling. See [WEEK7_ARCHITECTURE.md](WEEK7_ARCHITECTURE.md) and [WEEK7_VALIDATION.md](WEEK7_VALIDATION.md). Capture-derived predictions remain unclassified while feature parity is blocked; the original prepared-flow workflows below remain available.

The Week 6 frontend is a React/TypeScript application built with Vite. It uses the actual authenticated FastAPI endpoints and PostgreSQL-backed aggregates. There are no hardcoded dashboard counts or random inference results. The dark Aegis workspace keeps model outputs, final selected decisions, reference labels and analyst acknowledgment distinct.

## Structure and pages

`frontend/src/App.tsx` defines protected navigation, the workspace shell and login. Page modules are lazily loaded so charts do not inflate the sign-in bundle. `context/Auth.tsx` owns the user/session lifecycle, `services/api.ts` centralizes bearer headers and sanitized errors, `hooks/useData.ts` handles cancellable data fetching/refresh, `components/` contains common UI/charts, and `styles/main.css` contains shared responsive styling. Recharts renders actual aggregates; Lucide provides local SVG icons. No remote fonts or image services are required by the dashboard.

| Page | Actual behavior |
| --- | --- |
| Login | Username/password, busy/error states, bearer session, return to requested protected page; logout revokes the server session and clears tab storage. |
| Overview | Persisted flow/benign/suspicious/open-alert counts, suspicious prediction share, stored activity trends, decision breakdown, recent detections and model readiness. Reference FPR/recall remain separate and can be unavailable. |
| Analyze flows | Dataset selection, exact feature JSON, bounded JSON batches and UTF-8 CSV upload. Optional endpoint/reference metadata is separate. Accepted/rejected row accounting and stored detection links are displayed. CSV header download contains names only, never arbitrary default feature values. |
| Flow history | Server-side pagination, search, dataset/final-decision/category/strategy/date filters, sorting and detection detail links. Categories are explicitly RF model predictions. |
| Detection details | Persisted feature/context disclosure, RF/XGB binary probabilities and separate categories, AE error/frozen threshold/ratio, selected final rule/parameters, model fingerprint, timing and controlled SHAP generation/retrieval. |
| Alerts | Filtered model-generated alert table, explicit heuristic severity, acknowledgment/reopen actions and persistence-backed status refresh. Acknowledgment does not verify malicious activity. |
| Analytics | Actual submission/detection/alert time buckets, RF category signals among suspicious decisions, dataset-labeled counts and selected-rule activity. No cross-dataset quality claim is made. |
| Model registry | Verified component types, selected configurations, model fingerprints, loaded/verified/unavailable status, explanation support and exact feature schemas/vocabularies. No filesystem paths or secrets are exposed. |

Single-record results and batch results are linked to the persisted investigation view. Input mistakes show row/field information without discarding successful batch rows. The UI implements loading, empty, error, successful submission and acknowledgment states. Manual refresh refetches current API data; navigating back to overview loads fresh aggregates. Database pagination avoids downloading complete history into browser memory.

## Interpretation and accessibility

“Suspicious share” is the fraction flagged by the selected rule, not measured recall. Reference metrics use only optional submitted labels and are explicitly unverified; unlabeled flows never become assumed false/true positives. Different datasets retain separate schemas and model versions. Predicted attack categories are not confirmed incident types. AE output remains a binary reconstruction anomaly signal.

The detail page explains the supervised malicious-class output with actual signed SHAP contributions. It shows baseline + all contributions = model output, explicit output units and numerical error. The top 15 bars are a display subset; all values are retained in the cached API result. Positive/negative contributions raise/lower the named supervised output. The chart does not explain causality, AE error or the whole fusion decision.

Forms have visible labels, buttons expose accessible names, validation uses alerts, navigation uses links, tables have headers, and charts carry descriptions. Keyboard focus is visible. Reduced-motion preferences disable spinners; result meaning also uses text rather than color alone. On narrow screens navigation scrolls horizontally, cards stack, wide tables remain contained in horizontal scrollers and logout remains available. The browser suite checks the overview at a 390px viewport for document overflow. Desktop and mobile screenshots are included in [the acceptance report](WEEK6_VALIDATION.md).

## API and authentication

The default API base is `/api`. Vite proxies that path to `http://127.0.0.1:8126` during native development. Container Nginx proxies it to `backend:8000` on the Compose network. Optional `VITE_API_BASE` can change a native build's API origin; it must contain no secrets. The shipped container build uses relative same-origin paths and needs no frontend credential configuration.

Bearer tokens live in tab-scoped sessionStorage, not URLs or frontend source. On a protected 401 the API layer clears the token and routes the user to login. Server-side JWT/session checks remain authoritative; protected frontend navigation is not the security boundary. A page reload verifies `/auth/me` before showing the workspace. Logout clears local state even if the service is unavailable; server revocation can only be guaranteed when its logout request succeeds. The normal revoke-and-reject flow was tested. No password is retained in persistent browser storage.

## Development and verification

From `frontend/`, with Node.js 22 and npm:

```text
npm exec --yes --package=npm@11.6.2 -- npm ci
npm run dev
```

Open `http://localhost:5176`. The project-scoped npm command avoids a resolver error observed with the workstation's npm 10; it does not change the global installation. The lockfile is committed. Backend/PostgreSQL must already be running. For the primary Docker setup, open `http://localhost:8086` after following [DEPLOYMENT.md](DEPLOYMENT.md).

```text
npm run build
npm run test
npm run test:e2e
```

Isolated Vitest/Testing Library tests exercise authentication/navigation, dashboard states, filters/pagination, JSON submission, explanation display and alert acknowledgment with controlled network fixtures. Those tests are not claimed as real inference/database verification. Playwright end-to-end tests separately use the running Docker frontend/backend/PostgreSQL, actual frozen model artifacts and locally derived benchmark replay inputs. The default browser channel is the workstation's installed Edge; set `PLAYWRIGHT_CHANNEL` if another installed supported channel is needed. No test trace/video containing login credentials is published.

For the full local demonstration fixture set:

```powershell
.venv/Scripts/python.exe scripts/inspect_week6_models.py
.venv/Scripts/python.exe scripts/export_week6_demo.py
```

These commands require the earlier local processed data and prediction artifacts. Outputs stay ignored under `tmp/week6_demo/`: feature JSON for the single-record textarea, complete API envelopes, JSON record arrays and CSV files for each dataset. Choose the matching dataset before submitting them. These are explicit benchmark replays, not new/live traffic. A fresh clone can instead submit its own compatible records after trusted model artifacts are restored.

The browser suite writes screenshots under `docs/screenshots/week6/` and temporary reports under `tmp/`/ignored Playwright output folders. Actual test counts, full workflow results and screenshot links are recorded in [WEEK6_VALIDATION.md](WEEK6_VALIDATION.md).
