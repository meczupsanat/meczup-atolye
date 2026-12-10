#!/usr/bin/env python3
"""Validate the portable, versioned project handoff without external dependencies."""
from __future__ import annotations

import json
import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ERRORS: list[str] = []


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
