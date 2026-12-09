# aiday-demo · Lumina · Dreamina Seedance 2.5

[English](README.md) | [简体中文](README.zh-CN.md)

Select a gender and upload a front-facing half-body portrait. The app registers
the portrait in the Private Virtual Portrait Library and asynchronously creates
a cinematic Hong Kong video with **Dreamina Seedance 2.5**. Each submitted
browser window gets a unique `task_id`; a QR code lets the user reopen the task
page later and download the finished video.

## Features

- **Video agent pipeline** (background, state persisted to TOS):
  1. Upload the portrait to TOS (private).
  2. Create a per-project **asset group** (project ↔ asset-group one-to-one).
  3. Register the portrait as an asset, persist its asset-id, and poll until
     `Active`.
  4. Generate with `dreamina-seedance-2-5-260628`. The portrait is **Image 1**;
     the fixed visual reference is **Image 2**. Both images are passed strictly
     as `asset://<asset-id>`, never as raw image URLs. The full
     prompt is loaded from `src/aiday_demo/prompt_cantonese.txt`, prefixed with
     `人物性别是 - 男性。` or `人物性别是 - 女性。`. Auto-retry (backoff 5/20/45/60s)
     up to **4** attempts — newly registered assets need a few seconds before the
     inference API can resolve `asset://`, and the retry absorbs that.
  5. Re-host the signed video as a private object in the private bucket and
     verify with the authenticated storage SDK.
- **Video settings (fixed / selectable):**
  - Audio effects/dialogue **on**, prompt explicitly requires **no BGM**;
    watermark **off**.
  - Aspect ratio: `21:9` / `16:9` / `9:16` — **default `16:9`**.
  - Duration: `10s` / `20s` / `30s` — **default `30s`**.
  - Resolution: `720p` / `480p` — **default `480p`**.
  - Fixed reference image asset (configurable via `.env`):
    - Image 2 → `REFERENCE_IMAGE_ASSET_2`
  - The finished video is re-hosted as a private TOS object with
    `Content-Disposition: attachment`, so it downloads directly in mobile
    browsers (iOS Safari/Chrome, Android) instead of opening an inline player.
- **Web UI:**
  - Top title: **“Step into the Lead Role with Lumina (Powered by Dreamina
    Seedance 2.5)”**, fully visible within two lines.
  - i18n: 繁體中文 (default) / English.
  - Responsive desktop / mobile layout.
  - On mobile, the two-line title and compact `繁中 / EN` selector share one
    header row; the demo image uses the same horizontal width as the form.
  - Responsive demo image loaded from `DEMO_IMAGE_URL`, two accessible gender
    cards, gated image upload + preview, Generate button.
  - After submit: shows a QR code encoding the unique task URL.
  - The task page and backend video-task monitor poll every **60 seconds**.
  - Task page (via QR): shows *generating…*, *ready + download URL*, or
    *expired after 24h*.

## Layout

```
src/aiday_demo/
  config.py         # .env loader + settings
  tos_store.py      # TOS upload/read, private, content-type normalization
  asset_library.py  # signed AK/SK OpenAPI (CreateAssetGroup/CreateAsset/GetAsset)
  prompt_cantonese.txt # Seedance video prompt (single source of truth)
  video_client.py   # SeeDance-2.5 generation (asset:// reference)
  task_manager.py   # task lifecycle + background worker, state on TOS
  server.py         # FastAPI routes + static SPA
app/static/         # index.html, styles.css, i18n.js, app.js
docs/               # API references and source prompt (NOT committed to GitHub)
```

## Prerequisites — BytePlus services to enable

Enable the following in the [BytePlus console](https://console.byteplus.com/) with
one account, then create one IAM user whose AK/SK are used for everything below:

| Service | What to enable / create | Used for |
| --- | --- | --- |
| **IAM** | An IAM user + Access Key (AK/SK). Grant it TOS and ModelArk permissions. | `BYTEPLUS_AK` / `BYTEPLUS_SK` — authenticates TOS and the signed asset-library OpenAPI |
| **TOS** (Object Storage) | A private bucket in `ap-southeast-1` that permits object-level **private** ACLs. | Stores uploaded portraits, task state (`tasks/<task_id>/`), and the final private video. Each task uses a unique prefix and uploaded media is verified as readable through the authenticated SDK. → `TOS_BUCKET` / `TOS_REGION` / `TOS_ENDPOINT` |
| **ModelArk** | Activate the platform and create **endpoints/inference access** for a chat model, an image model, and the **Dreamina Seedance 2.5** video model. Create an **API key**. | `ARK_API_KEY` + `CHAT_MODEL` / `IMAGE_MODEL` / `VIDEO_MODEL` endpoint ids, called at `LLM_BASE_URL` |
| **Private Virtual Portrait Library** (Asset OpenAPI) | Available through the ModelArk / OpenAPI gateway (`open.byteplusapi.com`); no separate signup, but the IAM AK/SK must be allowed to call `CreateAssetGroup` / `CreateAsset` / `GetAsset`. | Registers portraits as `asset://` references. → `ARK_OPENAPI_HOST` / `ARK_OPENAPI_REGION` / `ARK_ASSET_PROJECT` |
| **veFaaS** + **API Gateway** | Only needed for cloud deployment (see below). | Hosts the app as an elastic multi-instance function behind an HTTPS gateway |

**Register the fixed reference image once**: upload it to your asset library
(the app's own `asset_library.py` calls, or the console), then paste the
returned asset-id into `REFERENCE_IMAGE_ASSET_2`.

Upload the Web UI preview image to `assets/demo.jpg` with object-level
`private`, or set `DEMO_IMAGE_URL` to another public image in the same
region. Keep the bucket ACL itself private.

## Configuration

All secrets and deployment-specific values live in `.env` (git-ignored). Copy the
template and fill in your own values:

```bash
cp .env.example .env
# then edit .env with the AK/SK, API key, bucket and model endpoint ids
```

`src/aiday_demo/config.py` loads `.env` at import time (no external dependency)
and never hardcodes a real credential. Keys:

| Key | Purpose |
| --- | --- |
| `BYTEPLUS_AK` / `BYTEPLUS_SK` / `BYTEPLUS_STS_TOKEN` | TOS + asset-library credentials. **Leave blank locally** — see below |
| `TOS_REGION` / `TOS_BUCKET` / `TOS_ENDPOINT` | Private TOS bucket and regional endpoint |
| `DEMO_IMAGE_URL` | Public demo image URL, normally `<authorized preview URL>/assets/demo.jpg` |
| `LLM_BASE_URL` / `ARK_API_KEY` | ModelArk endpoint + API key |
| `CHAT_MODEL` / `IMAGE_MODEL` / `VIDEO_MODEL` | ModelArk endpoint ids (video = Dreamina Seedance 2.5) |
| `ARK_OPENAPI_HOST` / `ARK_OPENAPI_REGION` / `ARK_ASSET_PROJECT` | Asset library OpenAPI |
| `REFERENCE_IMAGE_ASSET_2` | Fixed Seedance reference image asset-id |
| `HOST` / `PORT` | Server bind |
| `ACCESS_PASSWORD` | Optional cloud-only access gate (blank = disabled) |

### BytePlus credentials: local vs cloud

The same code runs in both places; only the credential source differs.

| Where | Source | Setup |
| --- | --- | --- |
| Local Mac | 12h STS auto-refreshed twice a day | `uv pip install -e ~/bpcreds`, leave `BYTEPLUS_AK/SK` empty |
| veFaaS / CI | AK/SK injected as function Envs | fill `BYTEPLUS_AK` / `BYTEPLUS_SK` (add `BYTEPLUS_STS_TOKEN` if temporary) |

`config.credentials()` returns a **per-request provider**: TOS and the signed
OpenAPI client ask for credentials on every call, so a long-running process picks
up refreshed STS automatically and never dies with `401` at the 12h mark. If
`bpcreds` is not installed (cloud image), it falls back to the static env AK/SK.

> **Never commit `.env`.** It is git-ignored along with `docs/`, logs and
> `__pycache__`. On the cloud, the same keys are passed as veFaaS function
> **Envs**, so no secret ever ships in the code zip or the repo.

## Run locally

```bash
uv sync

# One-shot: (re)start the server and stream logs (tail -f server.log)
./run_local.sh            # restart + follow log
./run_local.sh logs       # just follow server.log
./run_local.sh stop       # stop the server
# → http://127.0.0.1:8000/
```

`run_local.sh` runs uvicorn in the background (pid in `.server.pid`), writes to
`server.log` (git-ignored), and then follows it like `tail -f server.log`.
Ctrl-C stops the log stream; the server keeps running (use `stop` to kill it).

Or run it in the foreground directly:

```bash
.venv/bin/python -m aiday_demo
# → http://127.0.0.1:8000/
```

## Key endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/task` | Create a task, returns `task_id` |
| `POST` | `/api/task/{id}/generate` | Submit portrait + required gender; optional ratio/duration/resolution |
| `GET` | `/api/task/{id}` | Poll task status / video URL |
| `GET` | `/api/qrcode?url=…` | PNG data-URI QR code |
| `GET` | `/health` | Health check |


### Security update

Read [SECURITY-STARTUP.md](SECURITY-STARTUP.md) before deployment.
New tasks are tied to signed browser owners. Task state and generated media are
private. The browser obtains only an owner-checked media route; model inputs use
short-lived signed URLs. Production requires ACCESS_PASSWORD and SESSION_SECRET.
Old ownerless tasks and existing public objects are not migrated by this change.
Use a separately permitted preview image for the public landing page.
Cross-device QR sharing requires an explicit sharing feature and is currently unavailable.
