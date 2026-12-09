# Secure startup and compatibility

Copy `.env.example` to `.env`, fill provider credentials, then start with the
existing package command. Set `APP_ENV=production`, `ACCESS_PASSWORD` and a
random `SESSION_SECRET` of at least 32 characters before exposing the service.
All instances must share the same secret. Development without a password still
issues independent signed browser owners; knowing a task ID does not grant access.

New portrait, video and state objects are private. Persisted state contains object
keys; asset registration receives a fresh 15-minute signed portrait URL. The owner
reads the finished video through `/api/task/{task_id}/media`, which issues a
two-minute signed redirect. The video URL is still a temporary bearer capability
while valid; do not log it. Task responses and redirects disable shared caching.

Old ownerless tasks cannot be claimed automatically. Existing public cloud objects
are unchanged and require a separate authorized cleanup. QR links require the
same signed browser session; cross-device sharing is not enabled by this change.

Offline verification: `PYTHONPATH=src python -m pytest tests/test_security.py`.
