# Project instructions for Codex and other coding agents

## Read this first
1. `docs/GUNCEL_DURUM_064.md` — current supported version, source hashes, verified build/signing and MatePad user acceptance.
2. `docs/CODEX_DEVIR.md` — product intent, architecture, first next task, boundaries, and handoff.
3. `docs/TOPLU_GELISTIRME_PLANI.md` and `tablet/MATEPAD_TOPLU_KABUL.md` — original requirements and device checklist.

## Current source of truth
- The `main` branch now contains the working **0.64-test.1** source (Android code 64). Previous 0.55 main is preserved at `archive/main-v055-before-v064-20261117`.
- The 0.64 application source SHA is `0ceb0d018fae18cf555b9bcf6f79beab583ce8c6`. The later main commits add build workflow and documentation; no newer app version is implied.
- The 0.64 signed APK was installed on the MatePad. User reports successful launch and old records intact. **Full functional/device validation is still pending.**
- The earlier `docs/DURUM_RAPORU.md` covers 0.63 and is historical, not today's status.
- Never redo already implemented features merely because old PRs (#1–#9) remain in history.

## Work discipline
- Before coding: read the relevant source and existing tests, inspect the latest branch/commit, decide whether the behavior is already present.
- Changes on dedicated branch/PR. Keep a dated, testable mini-brief in `docs/gelistirmeler/` for each new feature.
- Update the status/handoff docs with the exact source commit, changed files, tests run, unresolved risks and one next action.
- Python tests (with dependencies available): `cd tablet && PYTHONPATH=sunucu:test python3 -m unittest discover -s test`.
- Distinguish historical test results from fresh results; don't claim Android/Chrome/device tests that were not run.
- Do not introduce external-paid calls, real publishing, personal data export or financial actions without specific user approval.

## Secrets, signing, devices
- **Never** commit or transmit signing keystore (.p12), passwords, tokens, user work, app databases or private audio to this repository or GitHub Actions.
- CI workflow builds unsigned APK only. A signed APK requires the authorized local key, independent signature verification, and an explicit install test; do not infer signing from CI success.
- Never ask the user to uninstall the current working app to test an update. Protect local data and require a verified backup. Restore only to an empty test target.
- Keep API/agent production approval, delivery approval, and publication approval distinct. Protect evidence lineage and prevent duplicate side effects.

## Immediate next work
- Do a **single 0.64 end-to-end device acceptance**: backup, real Eşik selected clip and SRT/VTT, old vs new phone approval, source-linked publication package, one DOCX poetry format sample, and one Iz ve Golge A/B/C/ZIP provenance sample.
- Record any failures as isolated issues, not as blanket evidence that the whole version failed.
