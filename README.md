# Kolla

> During development the project was called **Nöbetçi** ("on duty"). It was renamed **Kolla** (from the Turkish verb *kollamak*, "to keep watch over") so the product would not be confused with the school's *nöbetçi öğretmen* (duty teacher) role. Brand guide: [`docs/brand.md`](docs/brand.md).

- **Team number:** Group 2
- **Team members:** Cem Ayyıldız, Batuhan Türk, Aydın Alp Boyacı
- **Live app:** https://kolla-okul.duckdns.org (the live camera needs HTTPS)
- **Presentation / slides:** _to be added_

The user interface is in Turkish, because the product is built for schools in Türkiye. Role names, screen paths and demo usernames below are given as they appear in the app.

## Test / Demo Accounts

Each role has its own screen. All accounts share the same password: **`nobetci-demo-2026`**

| Role | Username | Screens |
| --- | --- | --- |
| Security guard (*güvenlik görevlisi*) | `guvenlik` | `/guvenlik`, `/kamera` |
| Vice principal (*müdür yardımcısı*) | `mudury` | `/yonetim`, `/kamera` |
| Principal (*müdür*) | `mudur` | `/yonetim`, `/kamera` |
| School counselor (*rehber öğretmen*) | `rehber` | `/rehberlik` |
| District education official (*ilçe millî eğitim yetkilisi*) | `ilce` | `/ilce` |

The live site runs with `PUBLIC_DEMO=true`: the login page shows the password and each role chip signs straight in, while password, staff and duty-shift changes are switched off so one visitor cannot lock the others out.

`/112` (the 112 emergency console, labelled "Simulation Mode") requires a login because it shows incident details; after signing in as the security guard, vice principal or principal, open it from the top menu. The only page without a login is `/gorev/<link>`, which the duty teacher opens on their phone: the link is signed, arrives by WhatsApp and is also shown in the management panel. Opening the link marks the incident as "seen"; the teacher does not need to press a separate button. To change a password, sign in and click your name in the top bar.

## Problem and Solution

Schools record every corridor on camera, but nobody is watching while an incident is happening. Footage is reviewed after the harm is done, bullying stays invisible because it is split into many small moments, and nobody keeps track of how late the response was. Kolla watches camera frames, classifies each incident by severity and routes it to the right person within seconds: for a critical incident, an alarm to security and management plus an emergency package for 112; for a fight without injuries, a task message to the nearest duty teacher; for possible bullying, a case file for the school counselor. Every step left unanswered is logged and appears in the report sent to the district.

Kolla is an early-warning and decision-support layer. It does not replace the security guard or the teacher, it does not take disciplinary action against anyone, and it does not claim to prevent every attack.

## Agentic Architecture

![Three agents share one incident record](docs/agent-mimarisi.png)

Three agents work on the same incident record. Each agent is an LLM tool-calling loop (`backend/app/llm/loop.py`): the model decides which tool to call and in what order, and every step is written to the database as an "agent decision trace" and shown live in the management panel.

- **LLM provider / model:** Google Gemini through its OpenAI-compatible endpoint. The primary model is `gemini-flash-lite-latest` (about 1 s per turn); the fallback is `gemini-flash-latest` with low reasoning effort, used when the primary fails. The provider is not hard-coded: `LLM_BASE_URL`, `LLM_MODEL` and `LLM_FALLBACK_*` in `.env` can point it at any OpenAI-compatible endpoint.
- **Agent tools:**
  - Incident agent: `describe_clip`, `get_zone_schedule`, `get_location_history`, `verify_multi_frame`, `alert_security_and_management`, `dispatch_emergency_package`, `find_duty_teacher`, `notify_duty_teacher`, `log_incident`
  - Audit agent: `get_response_stats`, `get_open_incidents`, `get_violations`, `build_report`
  - Pattern agent: `get_observations`, `open_case_file`, `add_to_case_file`, `adjust_threshold`, `get_clusters`, `build_counselor_report`
- **Multi-step flow:**
  1. The camera sends about 4 frames per second. A local pre-filter (motion measurement, optional YOLO-World object detection) singles out suspicious moments and cuts a 5-frame clip covering roughly the 3 seconds before the trigger; faces are blurred on the server before anything reaches the model. "Agent reviewing" on the camera page does not mean an incident; it means a clip was sent to the agent.
  2. The incident agent has the clip described with `describe_clip`, then checks the context: `get_zone_schedule` (which lesson is running in that room right now, which objects are normal there), `get_location_history`, and if needed `verify_multi_frame` for a second, independent look. This is the step where scissors in the art room become "threat suppressed".
  3. The agent calls the routing tool for the severity level and records a one-sentence justification with `log_incident`.
  4. For a medium-level incident nobody has to say "I'm on it": the duty teacher gets the message and goes, and the system reads the outcome from the scene itself. If the fight is no longer seen on camera for 75 seconds, the incident closes on its own and no violation is recorded against anyone. If the deadline passes while the fight is still going, the chain runs: duty teacher → vice principal → principal → district report, and every missed deadline is recorded as a violation. A critical incident, by contrast, must be claimed by security and never closes on its own.
  5. The pattern agent reviews low-level observations that accumulate at the same place and time slot and opens a case file; the counselor's "valid / unfounded" decision changes the threshold for that location.
- **Memory:** the incident log (every incident, justification and timing), the observation store (by place and time slot) and the feedback store (thresholds adjusted by counselor decisions).
- **Rules enforced in code (not left to the model):**
  - The critical level requires two independent signals; an alarm request backed by a single signal is rejected.
  - If the model does not answer or stops without a decision, the incident is not lost; it goes to the vice principal as "manual review".
  - Response deadlines run on a deterministic timer; a safety deadline must not depend on the LLM provider being up.
  - A medium-level (fight) notification is rejected unless the scene description shows physical conflict between at least two people; one person's hand movement is not a fight.
  - The person count includes only those involved; bystanders are counted separately.
  - If an open incident at the same level exists at the same location within 3 minutes, the new clip is attached to it and no second alarm is sent.
  - 112 is never called automatically.

## Tech Stack and Deployment

- **Frontend:** React 18, Vite, TypeScript; Radix UI (tabs, switches, tooltips), Motion (animation), Phosphor Icons, Sonner (toasts), NumberFlow (live counters); Archivo and Martian Mono fonts (self-hosted)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2, OpenCV (YuNet face detection), httpx
- **Database:** PostgreSQL 16. The schema is versioned with Alembic migrations and applied on startup (`backend/app/migrations/`).
- **Deployment:** Docker Compose (PostgreSQL + API + Caddy + backups) on a Google Cloud Compute Engine VM (`e2-small`, `europe-west1`). The database is backed up compressed every 6 hours and backups older than 7 days are deleted (`deploy/backup.sh`). The firewall rule for the app opens only ports 80 and 443; SSH is on 22. Caddy serves the static frontend, proxies `/api` and the WebSocket to the API, and obtains the HTTPS certificate itself.
- **Templates / starters / MCP used:** No template was used. Claude Code was used during development. Third-party components: the OpenCV Zoo YuNet face detection model (`backend/app/vision/models/`, MIT licence); optional Ultralytics YOLO-World (AGPL-3.0 licence, installed only with `WITH_YOLO=1`).

## Local Setup

1. Copy `.env.example` to `.env` and fill in the required values (`POSTGRES_PASSWORD`, `JWT_SECRET`, `WEBHOOK_SECRET`, `SEED_PASSWORD`, `LLM_*`).
2. Start everything with Docker:
   - `docker compose up -d --build`
   - The app opens at `http://localhost`.
3. Development without Docker:
   - Backend: `cd backend && uv sync && SEED_PASSWORD=nobetci-demo-2026 uv run uvicorn app.main:app --port 8000` (uses SQLite when no database is configured)
   - Frontend: `cd frontend && npm install && npm run dev` → `http://localhost:5173`
4. Checks:
   - `cd backend && uv run ruff check . && uv run pytest`
   - `cd frontend && npm run lint && npm test && npm run build`

## Deploying to a Server

`deploy/push.sh user@host` copies the working tree to `/opt/nobetci` on the server and runs `deploy/bootstrap.sh` there, which installs Docker if needed, creates `.env` with freshly generated secrets on the first run and (re)starts the stack. After the first run, add `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` to `/opt/nobetci/.env` and run the script again.

To serve HTTPS, set `SITE_ADDRESS` in `.env` to the domain (for example `SITE_ADDRESS=kolla.example.com`) and `PUBLIC_BASE_URL` to `https://` plus that domain; Caddy obtains the certificate itself. Without a domain, `<server-ip>.sslip.io` resolves to the server IP and works the same way.

## Staff Management

The principal and vice principal add and remove staff under **Management panel → Duty and staff** (*Yönetim paneli → Nöbet ve personel*); records live in the `users` table. A person added without a password only receives notifications; with a password (at least 8 characters) they can sign in to their own screen. A person named in the incident log (assigned, claimed, or called 112) cannot be deleted, so the response record stays intact; they are marked "Not on site" (*Yerinde değil*) instead. Nobody can delete their own account.

## Local Pre-filter: the Model Only When Needed

Question: does the AI watch every camera 24/7? It should not. Free local code watches the cameras; the model is the expert consulted only in a new situation, with a few face-blurred frames. The design is in `docs/superpowers/specs/2026-12-19-local-prefilter-design.md` and the implementation is on the `feat/local-prefilter` branch:

- Motion measurement and face blurring run on every frame; with no motion, nothing else runs.
- With motion, a YOLO-World model fixed to school classes (ONNX, no torch required, ~40 ms per frame) finds people and dangerous objects.
- With nobody in the frame, the model is never called: empty corridors, doors, lighting changes and nights cost nothing.
- With people in the frame, the model is called only in a new situation: someone new enters, intense movement continues between two people in contact, someone falls, or the local model sees a weapon. A scene the model called "normal" is rechecked at intervals growing from 1 to 5 minutes.
- If the first vision call clearly says "normal", the incident closes without running the agent (1 call instead of about 6).
- Measurement: on the demo videos, person detection also worked through a phone screen; weapon detection on a phone screen failed. That is why the weapon decision is left to the large model, not the local one.

## Privacy

- There is no face recognition, no identification and no per-student profile. Patterns are kept by place and time slot, not by person.
- Raw frames are never written to disk and never leave the server. Only face-blurred frames are sent to the model.
- If there is no threat, the frame is dropped from memory and only a text record stays in the database. For confirmed incidents a single blurred evidence frame is kept; frames past the retention period (30 days by default) are deleted by an hourly job.
- The district official sees numbers only and has no access to any image.

## Known Limitations

- **The 112 dispatch is a simulation.** 112 has no public interface for automated reports, and a false report is a crime. The emergency package only reaches the "Simulation Mode" console at `/112`; the "Call 112" button does not actually place a call, it records who pressed it and when.
- **The footage is staged.** The demo uses only scenes acted by team members and fictional videos (film, TV, stock); no real school or student footage is used.
- **The live camera needs HTTPS.** Browsers allow camera access only on HTTPS or localhost. Over plain HTTP the `/kamera` page works with video upload only.
- **Face blurring does not fully hide identity.** Clothing and build stay visible; very small or turned-away faces can be missed.
- **Object detection is optional.** With `WITH_YOLO=0` the pre-filter only measures motion; the two signals required for a critical decision then come from two independent assessments by the vision model.
- **There is no phone call for critical incidents.** A critical alarm not claimed within 30 seconds is repeated on screens and escalated up the chain; no service that phones management is connected.
- **WhatsApp notifications use a third-party service in the demo.** Critical incidents notify security and management, medium incidents notify the duty teacher, and escalations notify the next role by WhatsApp (no image in the message; location, incident type and a link only). In the demo, messages go through CallMeBot: they reach only numbers that opted in from their own phone, delivery can lag by a minute or two, and the text passes through that service's servers, so it is not suitable for real school use. The official routes are implemented and were tried with real accounts, but needed account approval: the Twilio trial account rejected free-form text (`21654 ContentSid Required`), and the Meta WhatsApp Cloud API locked the new business account (`131031 Business Account locked`). CallMeBot delivers only 16 messages per number per 4 hours immediately and queues and delays the rest. So staff sharing a number get one message, a number already notified about an incident is not messaged again for that incident's escalations, and if the service reports it is busy, sending is retried after 3 and 8 seconds. Panel notifications and the duty teacher's task link work independently of WhatsApp.
- **Playing video from a phone is a demo setting.** With `SCREEN_REPLAY_DEMO=true`, footage on a screen held up to the camera is treated as the scene itself. It must be off in real use; while it is on, any footage shown on a screen can create an incident.
- **Classification is a vision-language model's interpretation.** False alarms and missed incidents are possible; that is why the system records every decision with its justification and leaves the final decision to a person. The critical knife scenario is verified by automated tests; it has been tried with the real model on a limited number of scenes.
- **Single server, single process.** The camera frame buffer, trigger counters, login rate limit and live notification channel live in the API process's memory. If the API restarts, clips in flight are lost, and a second server cannot be added; scaling would require moving this state to a shared store such as Redis. Each update takes the site down for about half a minute.
- **Backups are on the same server.** If the disk itself is lost, the backups go with it; no off-site copy is set up.
- **The session token is kept in the browser's local storage** and carried in the URL for the live connection. A script injected into the page could read it; there has been no move to an `HttpOnly` cookie. Demo accounts share one password; there is no two-factor authentication.
- **Monitoring is limited.** The container health check also probes the database and errors are logged, but no error tracking or alerting service is connected.
- **In the live version, model calls are triggered by motion.** A camera sends at most one clip every 20 seconds (3–5 model requests per clip); there is no daily quota limit. If the quota runs out, incidents fall to management as "manual review". The local pre-filter, where the model is called only in a new situation, is being developed on the `feat/local-prefilter` branch (see "Local Pre-filter" above) and is not live yet.
- **Tests verify the rules, not the model's accuracy.** The 101 backend tests run against a fake model with scripted scenarios; the real model's accuracy and false-alarm rate have not been measured. There is no end-to-end browser test of the UI.
- **"The fight is over" is based on what the camera sees.** If the fight moves out of frame or the camera misses the moment, the incident can be treated as over; that is why the incident record is never deleted, stays visible in the management panel, and an authorised person later adds a note and closes it.
- **Deadlines are suggestions** (critical 30 s, duty teacher 3 min, vice principal and principal 2 min). They can be shortened for a demo; the active values are shown in the top bar of the UI.
- **No legal review has been done.** Use with real students requires a legal assessment under KVKK (Türkiye's personal data protection law) and permission from the Ministry of National Education.

Product requirements: [`docs/PRD.md`](docs/PRD.md)
