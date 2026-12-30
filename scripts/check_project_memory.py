#!/usr/bin/env python3
"""Validate the portable, versioned project handoff without external dependencies."""
from __future__ import annotations

import json
import ast
import datetime
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ERRORS: list[str] = []
STALE_DAYS = 7  # updated_at son commit'ten en çok bu kadar uzak olabilir


def check(ok: bool, message: str) -> None:
    if not ok:
        ERRORS.append(message)
        print(f"ERROR: {message}", file=sys.stderr)
    else:
        print(f"OK: {message}")


def file_exists(rel: str) -> bool:
    if Path(rel).is_absolute() or ".." in Path(rel).parts:
        return False
    return (ROOT / rel).is_file()


def gradle_field(contents: str, name: str) -> str | None:
    match = re.search(r"(?m)^\s*" + re.escape(name) + r"\s+['\"]?([^'\"\s]+)", contents)
    return match.group(1) if match else None


def first_section(text: str) -> str:
    """Başlık satırından sonraki ilk `## ` bölümü (giriş belgelerinde güncel kayıt en üstte durur)."""
    parts = re.split(r"(?m)^## ", text, maxsplit=2)
    return parts[1] if len(parts) > 1 else ""


def check_staleness(state: dict, current: dict) -> None:
    """D9 (SON_HAL 8c): giriş belgeleri PR'daki dalı ve güncel sürümü göstermiyorsa CI düşer."""
    branch, version = current.get("branch"), current.get("version")
    check(isinstance(branch, str) and bool(branch), "project-state current.branch is set")
    if not (isinstance(branch, str) and isinstance(version, str)):
        return
    start = (ROOT / "docs/00_BASLA.md").read_text(encoding="utf-8") if file_exists("docs/00_BASLA.md") else ""
    top = first_section(start)
    check(branch in top and version in top, f"docs/00_BASLA.md first section names branch {branch} and version {version}")
    stale = re.findall(r"Aktif dal `([^`]+)`", start)
    check(all(name == branch for name in stale), f"docs/00_BASLA.md has no other 'Aktif dal' than {branch}")
    roadmap = (ROOT / "docs/YOL_HARITASI.md").read_text(encoding="utf-8") if file_exists("docs/YOL_HARITASI.md") else ""
    check(version in first_section(roadmap), f"docs/YOL_HARITASI.md first section names version {version}")
    record = current.get("release_record")
    if isinstance(record, str) and file_exists(record):
        check(branch in (ROOT / record).read_text(encoding="utf-8"), "release record names the working branch")
    nxt = str(state.get("next_action") or "")
    check(bool(re.search(r"\bS[0-9]+\b|\bD[0-9]+\b|kabul|imza", nxt)), "next_action names a concrete step")


def _date(value) -> datetime.date | None:
    try:
        return datetime.date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True, timeout=15,
                              text=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def python_test_count() -> int | None:
    """CI'nin keşfiyle aynı sayı (testler koşmaz, ~1 sn). Eksik paketli ortamda None: sayı güvenilir değildir."""
    code = ("import unittest as u; l=u.TestLoader(); s=l.discover('test'); "
            "print('SAYI', s.countTestCases(), len(l.errors))")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(["sunucu", "test"]), "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT / "tablet", env=env, capture_output=True,
                             text=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"SAYI (\d+) (\d+)", out)
    return int(found.group(1)) if found and found.group(2) == "0" else None


def screen_counts() -> dict[str, int]:
    spec = importlib.util.spec_from_file_location("ekran_envanteri", ROOT / "scripts/ekran_envanteri.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {"ekran": len(module.inventory()), **module.budget()}


def check_facts(state: dict, current: dict) -> None:
    """L16: elle yazılan sayılar, tarih ve kurulu sürüm gerçekle karşılaştırılır (12 Aralık'ta donmuş kayıt geçmişti)."""
    counts = (current.get("tests") or {}).get("counts") or {}
    actual = {"browser": len(list((ROOT / "tablet/test").glob("*browser.cjs"))), **screen_counts()}
    python = python_test_count()
    if python is None:
        print("WARN: Python tests cannot be discovered here (missing packages); test count skipped")
    else:
        actual["python"] = python
    for key, value in actual.items():
        check(counts.get(key) == value, f"project-state tests.counts.{key} is {counts.get(key)}, repository has {value}")

    updated = _date(state.get("updated_at"))
    check(updated is not None, "updated_at is an ISO date")
    installed = current.get("installed_on_device") or {}
    name, code, day = installed.get("version"), installed.get("version_code"), _date(installed.get("date"))
    check(isinstance(name, str) and file_exists(f"docs/surumler/{name}.md"),
          f"installed_on_device.version is an exact version with a release record: {name}")
    check(type(code) is int and code <= int(current.get("version_code") or 0),
          "installed version code is not ahead of the source")
    check(day is not None and updated is not None and day <= updated, "installed_on_device.date is not after updated_at")
    same = (name, code) == (current.get("version"), current.get("version_code"))
    accepted = (current.get("user_device_acceptance") or {}).get("installed_and_opened")
    check(accepted is same, "user_device_acceptance.installed_and_opened agrees with installed_on_device")

    sha = current.get("last_verified_source_commit")
    check(isinstance(sha, str) and bool(re.fullmatch(r"[a-f0-9]{7,40}", sha)), "last_verified_source_commit is a commit SHA")
    head_day = _date((_git("log", "-1", "--format=%cs") or "").strip())
    if updated and head_day:
        check(abs((head_day - updated).days) <= STALE_DAYS,
              f"updated_at ({updated}) is within {STALE_DAYS} days of the last commit ({head_day})")
    # Sığ kopyada (Android işi) commit bulunmayabilir; tam geçmişte bu dalın geçmişinde olmalı.
    if isinstance(sha, str) and _git("rev-parse", "--is-shallow-repository") == "false":
        check(_git("merge-base", "--is-ancestor", sha, "HEAD") is not None,
              f"last_verified_source_commit {sha} is in this history")


def main() -> int:
    state_path = ROOT / "project-state.json"
    if not state_path.is_file():
        check(False, "project-state.json missing")
        return 1
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        check(False, f"state JSON unreadable: {error}")
        return 1

    check(state.get("schema_version") == 1, "project-state schema_version=1")
    check(state.get("stable_branch") == "main", "main is the base reference")
    current = state.get("current", {})
    version = current.get("version")
    version_code = current.get("version_code")
    app_id = current.get("application_id")
    check(isinstance(version, str) and bool(re.fullmatch(r"\d+\.\d+(?:-[A-Za-z0-9.]+)?", version)), "valid version name")
    check(type(version_code) is int and version_code > 0, "positive integer version code")
    check(isinstance(app_id, str) and bool(re.fullmatch(r"[A-Za-z][\w]*(?:\.[A-Za-z][\w]*)+", app_id)), "valid package id")

    gradle_path = ROOT / "tablet/app/build.gradle"
    if gradle_path.is_file():
        gradle = gradle_path.read_text(encoding="utf-8")
        check(gradle_field(gradle, "versionName") == version, "Android versionName matches project-state")
        check(gradle_field(gradle, "versionCode") == str(version_code), "Android versionCode matches project-state")
        check(gradle_field(gradle, "applicationId") == app_id, "Android applicationId matches project-state")
    else:
        check(False, "tablet/app/build.gradle exists")

    public_version = ROOT / 'tablet/sunucu/build_info.py'
    if public_version.is_file():
        constants={}
        for node in ast.parse(public_version.read_text(encoding='utf-8')).body:
            if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
                constants[node.targets[0].id]=ast.literal_eval(node.value)
        check((constants.get('VERSION'),constants.get('VERSION_CODE'),constants.get('APPLICATION_ID'))==
              (version,version_code,app_id),'diagnostic version matches Android and project-state')

    for name in [
        "docs/00_BASLA.md", "docs/PROJE_PUSULASI.md", "docs/MIMARI_HARITASI.md",
        "docs/SURUM_VE_DEVIR_PROTOKOLU.md", "docs/GUVENLIK_VE_DOSYA_HARITASI.md",
        "docs/KARAR_GUNLUGU.md", "docs/YOL_HARITASI.md", "AGENTS.md", "CLAUDE.md",
        "docs/gelistirmeler/README.md",
    ]:
        check(file_exists(name), f"required document: {name}")

    check(state.get("entry_point") == "docs/00_BASLA.md", "stable entry_point")
    for label, location in (state.get("pointers") or {}).items():
        check(isinstance(location, str) and file_exists(location), f"pointer {label}: {location}")
    record_path = current.get("release_record")
    check(isinstance(record_path, str) and file_exists(record_path), "current release record exists")
    if isinstance(record_path, str) and file_exists(record_path):
        record = (ROOT / record_path).read_text(encoding="utf-8")
        check(isinstance(version, str) and version in record, "release record contains current version")
        check(isinstance(version_code, int) and str(version_code) in record, "release record contains version code")
        signed = current.get("signed_package", {})
        signed_sha = signed.get("sha256")
        if current.get("status") == "unsigned_candidate":
            check(signed_sha is None, "unsigned candidate does not claim to have a signed APK")
            check("not signed" in record.lower() or "imzalanmadı" in record.lower(),
                  "candidate release record explicitly states unsigned status")
        else:
            check(isinstance(signed_sha, str) and bool(re.fullmatch(r"[a-f0-9]{64}", signed_sha)),
                  "signed APK SHA-256 is correctly formatted")
            check(isinstance(signed_sha, str) and signed_sha in record, "release record contains signed APK SHA-256")
    source_sha = current.get("source_application_commit")
    if current.get("status") == "unsigned_candidate":
        base = current.get("base_source_commit")
        check(source_sha is None and isinstance(base, str) and bool(re.fullmatch(r"[a-f0-9]{40}", base)),
              "unsigned candidate has traceable base and CI determines exact source SHA")
    else:
        check(isinstance(source_sha, str) and bool(re.fullmatch(r"[a-f0-9]{40}", source_sha)),
              "source commit is full SHA")
    check(file_exists(current.get("open_acceptance", "")), "next acceptance task has a file")
    check_staleness(state, current)
    check_facts(state, current)
    check(bool(state.get("next_action")), "one concrete next action is defined")

    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT,
            capture_output=True, check=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        print("WARN: git index unavailable; tracked-secret filename guard skipped")
    else:
        tracked = [p.decode("utf-8", "replace") for p in result.stdout.split(b"\0") if p]
        forbidden_exts = (".p12", ".jks", ".keystore", ".apk", ".aab", ".sqlite3")
        forbidden_names = {".env", "id_rsa", "id_ed25519", "credentials.json"}
        forbidden_paths = [p for p in tracked if (
            p.lower().endswith(forbidden_exts)
            or Path(p).name.lower() in forbidden_names
            or p.startswith("tablet/sunucu/Meczup/")
            or p.startswith("veri/")
        )]
        check(not forbidden_paths, "no tracked signing keys, APKs or app databases")
        if forbidden_paths:
            print("Forbidden tracked paths: " + ", ".join(forbidden_paths), file=sys.stderr)

    if ERRORS:
        print(f"\nFAIL: {len(ERRORS)} handoff consistency checks failed", file=sys.stderr)
        return 1
    print("\nPASS: project handoff points at current Android version and files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
