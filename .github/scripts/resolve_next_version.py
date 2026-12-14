#!/usr/bin/env python3
"""Resolve and auto-bump Flutter app version/build against Google Play & Git tags."""

from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
TAG_VERSION_RE = re.compile(
    r"^(?:v|version-)(\d+\.\d+\.\d+)(?:-(?:alpha|beta|internal)\.(\d+)|\+(\d+))?$"
)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def parse_pubspec_version(pubspec_text: str) -> tuple[str, int]:
    """Extract (version_name, build_number) from pubspec.yaml contents."""
    match = re.search(r"^version:\s*([^\s+#]+)(?:\+(\d+))?", pubspec_text, re.MULTILINE)
    if not match:
        raise ValueError("Could not find a valid 'version:' line in pubspec.yaml")
    version_name = match.group(1).strip()
    build_number = int(match.group(2) or "1")
    return version_name, build_number


def parse_tag_version_and_build(tag_name: str) -> tuple[str | None, int | None]:
    """Extract (version_name, build_number) from a release git tag."""
    match = TAG_VERSION_RE.match(tag_name.strip())
    if not match:
        return None, None
    version_name = match.group(1)
    build_str = match.group(2) or match.group(3)
    return version_name, int(build_str) if build_str else None


def get_existing_tags(exclude_tag: str | None = None) -> list[str]:
    """Return local git tags matching v* or version-*, excluding the active tag."""
    result = subprocess.run(
        ["git", "tag", "-l"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return []
    tags: list[str] = []
    for line in result.stdout.splitlines():
        tag = line.strip()
        if not tag or (exclude_tag and tag == exclude_tag):
            continue
        if tag.startswith("v") or tag.startswith("version-"):
            tags.append(tag)
    return tags


def _sign_jwt_rs256(header_payload: bytes, private_key_pem: str) -> bytes:
    """Sign JWT payload with RS256 using openssl CLI (no third-party deps)."""
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as key_file:
        key_file.write(private_key_pem)
        key_path = key_file.name
    try:
        os.chmod(key_path, 0o600)
        proc = subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", key_path],
            input=header_payload,
            capture_output=True,
            check=True,
        )
        return proc.stdout
    finally:
        if os.path.exists(key_path):
            os.remove(key_path)


def _http_json(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> dict:
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def get_google_play_max_version_code(service_account_path: str, package_name: str) -> int:
    """Query Google Play Developer API for the highest uploaded versionCode."""
    if not service_account_path or not os.path.isfile(service_account_path):
        return 0

    try:
        with open(service_account_path, encoding="utf-8") as fh:
            creds = json.load(fh)
        client_email = creds["client_email"]
        private_key = creds["private_key"]

        now = int(time.time())
        header = _b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode("utf-8"))
        claims = _b64url(
            json.dumps(
                {
                    "iss": client_email,
                    "scope": "https://www.googleapis.com/auth/androidpublisher",
                    "aud": "https://oauth2.googleapis.com/token",
                    "iat": now,
                    "exp": now + 3600,
                }
            ).encode("utf-8")
        )
        signing_input = f"{header}.{claims}".encode("ascii")
        signature = _b64url(_sign_jwt_rs256(signing_input, private_key))
        jwt_assertion = f"{header}.{claims}.{signature}"

        token_body = urllib.parse.urlencode(
            {
                "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                "assertion": jwt_assertion,
            }
        ).encode("ascii")
        token_resp = _http_json(
            "https://oauth2.googleapis.com/token",
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            body=token_body,
        )
        access_token = token_resp["access_token"]
        auth_headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

        base_url = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{package_name}/edits"
        edit_resp = _http_json(base_url, method="POST", headers=auth_headers, body=b"{}")
        edit_id = edit_resp["id"]

        codes: list[int] = []
        try:
            bundles_resp = _http_json(f"{base_url}/{edit_id}/bundles", headers=auth_headers)
            for bundle in bundles_resp.get("bundles", []):
                if "versionCode" in bundle:
                    codes.append(int(bundle["versionCode"]))

            tracks_resp = _http_json(f"{base_url}/{edit_id}/tracks", headers=auth_headers)
            for track in tracks_resp.get("tracks", []):
                for release in track.get("releases", []):
                    for vc in release.get("versionCodes", []):
                        codes.append(int(vc))
        finally:
            try:
                _http_json(f"{base_url}/{edit_id}", method="DELETE", headers=auth_headers)
            except Exception:
                pass

        return max(codes, default=0)
    except Exception as exc:
        print(
            f"⚠️ Warning: could not query Google Play max versionCode ({exc}); falling back to git tags.",
            file=sys.stderr,
        )
        return 0


def compute_next_version(
    current_version: str,
    current_build: int,
    max_play_code: int,
    other_tags: list[str],
    explicit_build: str = "",
) -> dict[str, object]:
    """Compute a guaranteed non-colliding (version_name, build_number) pair."""
    semver_match = SEMVER_RE.match(current_version)
    if not semver_match:
        raise ValueError(f"Unsupported version format '{current_version}'; expected X.Y.Z")
    major, minor, patch = (int(x) for x in semver_match.groups())

    existing_versions: set[str] = set()
    tag_builds: list[int] = []
    for tag in other_tags:
        t_ver, t_build = parse_tag_version_and_build(tag)
        if t_ver:
            existing_versions.add(t_ver)
        if t_build is not None:
            tag_builds.append(t_build)

    max_tag_build = max(tag_builds, default=0)
    highest_used_build = max(max_play_code, max_tag_build)

    did_auto_bump = False
    if explicit_build.strip():
        requested_build = int(explicit_build.strip())
        if requested_build <= max_play_code:
            target_build = max_play_code + 1
            did_auto_bump = True
        else:
            target_build = requested_build
    elif current_build <= highest_used_build:
        target_build = highest_used_build + 1
        did_auto_bump = True
    else:
        target_build = current_build

    target_version = f"{major}.{minor}.{patch}"
    if did_auto_bump or target_version in existing_versions:
        if target_version == current_version and did_auto_bump:
            patch += 1
            target_version = f"{major}.{minor}.{patch}"
        while target_version in existing_versions:
            patch += 1
            target_version = f"{major}.{minor}.{patch}"
        if target_version != current_version:
            did_auto_bump = True

    return {
        "version_name": target_version,
        "build_number": target_build,
        "did_auto_bump": did_auto_bump,
        "max_play_code": max_play_code,
        "max_tag_build": max_tag_build,
    }


def update_version_files(
    pubspec_path: str,
    constants_path: str,
    version_name: str,
    build_number: int,
    date_str: str,
) -> None:
    """Persist resolved version_name and build_number into pubspec.yaml & app_constants.dart."""
    with open(pubspec_path, encoding="utf-8") as fh:
        pubspec_text = fh.read()
    new_pubspec, pub_count = re.subn(
        r"^version:\s*.*$",
        f"version: {version_name}+{build_number}",
        pubspec_text,
        count=1,
        flags=re.MULTILINE,
    )
    if pub_count != 1:
        raise ValueError(f"Failed to update version line in {pubspec_path}")
    with open(pubspec_path, "w", encoding="utf-8") as fh:
        fh.write(new_pubspec)

    if os.path.isfile(constants_path):
        with open(constants_path, encoding="utf-8") as fh:
            const_text = fh.read()
        new_const = re.sub(
            r"static const String appVersion = '.*?';",
            f"static const String appVersion = '{version_name}';",
            const_text,
            count=1,
        )
        new_const = re.sub(
            r"static const String appReleaseDate = '.*?';",
            f"static const String appReleaseDate = '{date_str}';",
            new_const,
            count=1,
        )
        with open(constants_path, "w", encoding="utf-8") as fh:
            fh.write(new_const)


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve next non-colliding release version.")
    parser.add_argument("--pubspec", default="pubspec.yaml")
    parser.add_argument("--constants", default="lib/core/constants/app_constants.dart")
    parser.add_argument("--service-account", default="")
    parser.add_argument("--package-name", default="woostore.dev.rattil")
    parser.add_argument("--explicit-build", default="")
    parser.add_argument("--ref-name", default="")
    parser.add_argument("--ref-type", default="")
    parser.add_argument("--github-output", default="")
    args = parser.parse_args()

    with open(args.pubspec, encoding="utf-8") as fh:
        current_version, current_build = parse_pubspec_version(fh.read())

    exclude_tag = args.ref_name if args.ref_type == "tag" and args.ref_name else None
    other_tags = get_existing_tags(exclude_tag=exclude_tag)
    max_play_code = get_google_play_max_version_code(args.service_account, args.package_name)

    resolved = compute_next_version(
        current_version=current_version,
        current_build=current_build,
        max_play_code=max_play_code,
        other_tags=other_tags,
        explicit_build=args.explicit_build,
    )

    version_name = str(resolved["version_name"])
    build_number = int(resolved["build_number"])
    did_auto_bump = bool(resolved["did_auto_bump"])

    if did_auto_bump:
        today = datetime.now(timezone.utc).strftime("%d-%m-%Y")
        update_version_files(args.pubspec, args.constants, version_name, build_number, today)
        print(
            f"🔄 Auto-bumped version: {current_version}+{current_build} -> {version_name}+{build_number} "
            f"(Play max={max_play_code}, Tag max={resolved['max_tag_build']})"
        )
    else:
        print(
            f"✅ Version {version_name}+{build_number} is already higher than "
            f"Play max ({max_play_code}) and tag max ({resolved['max_tag_build']})."
        )

    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as out:
            out.write(f"VERSION_NAME={version_name}\n")
            out.write(f"BUILD_NUMBER={build_number}\n")
            out.write(f"DID_AUTO_BUMP={'true' if did_auto_bump else 'false'}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
