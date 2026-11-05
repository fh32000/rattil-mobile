---
name: flutter-release-automation
description: >-
  Standard operating procedure for releasing the Rattil (ورتِّله) Flutter mobile application.
  Guides AI agents on release preparation, version bumping in pubspec.yaml and app_constants.dart,
  GitFlow branch promotion, release tagging, and post-release GitHub Actions workflow monitoring with
  automated failure triage and Google Play deployment verification. Activate whenever the user requests
  creating, publishing, preparing, or deploying a release for Rattil.
---

# Rattil Release Automation Skill 🚀

This skill guides AI agents through the complete, safe, and automated release lifecycle of the **Rattil (ورتِّله - تطبيق القرآن الكريم)** mobile application (`woostore.dev.rattil`) — from version bump and GitFlow promotion all the way to cloud CI/CD deployment verification on Google Play Console and GitHub Releases.

---

## 🎯 Core Principles & Golden Rules

> [!CAUTION]
> **CRITICAL RULE 1: Never Run Local Release Builds Automatically.**
> Local Gradle release compilation (`bash scripts/build_release.sh --local` or `flutter build apk/appbundle`) consumes intense CPU, RAM, and time on the developer's machine.
> **The default, standard delivery pipeline is ALWAYS cloud-based GitHub Actions CI/CD triggered via Git Tag & Push.**
> Run local builds ONLY when the developer explicitly requests: *"ابني محلياً"* / *"build locally"* / *"أريد ملف الـ APK على جهازي"*.

> [!IMPORTANT]
> **CRITICAL RULE 2: Standard GitFlow Promotion Discipline.**
> Rattil strictly follows GitFlow:
> 1. Never commit release preparation directly onto `main`.
> 2. Always create a dedicated branch from `develop`: `chore/<dev>/rattil/release-v<version>`.
> 3. Merge the release branch into `develop` (`--no-ff`), then promote `develop` into `main` (`--no-ff`).
> 4. Create an annotated git tag `v<version>` exclusively on `main` and push to remote to trigger the cloud release workflow.

> [!IMPORTANT]
> **CRITICAL RULE 3: Workflow Monitoring is Mandatory.**
> After pushing the release tag, you MUST monitor the triggered GitHub Actions workflow (`.github/workflows/google_play_release.yml`) until it completes. The release is **NOT** considered done until `conclusion == "success"` is confirmed for all steps, and deployment to Google Play Store is verified.

---

## 📋 Release Execution Lifecycle (Step-by-Step)

```
┌──────────────────────────────────────────────┐
│ 1. فحص حالة المشروع والتأكد من نجاح الفحوصات │
└──────────────────────┬───────────────────────┘
                       ▼
┌──────────────────────────────────────────────┐
│ 2. رفع رقم الإصدار (pubspec & app_constants) │ ──> e.g. 1.0.19+7 -> 1.0.20+8
└──────────────────────┬───────────────────────┘
                       ▼
┌──────────────────────────────────────────────┐
│ 3. إنشاء فرع مخصص من develop                 │ ──> chore/<dev>/rattil/release-v<ver>
└──────────────────────┬───────────────────────┘
                       ▼
┌──────────────────────────────────────────────┐
│ 4. دمج الفرع في develop (--no-ff)            │ ──> git merge --no-ff
└──────────────────────┬───────────────────────┘
                       ▼
┌──────────────────────────────────────────────┐
│ 5. ترقية develop إلى main (--no-ff)          │ ──> git checkout main && git merge
└──────────────────────┬───────────────────────┘
                       ▼
┌──────────────────────────────────────────────┐
│ 6. إنشاء Tag موثق على main                   │ ──> git tag -a "v<version>"
└──────────────────────┬───────────────────────┘
                       ▼
┌──────────────────────────────────────────────┐
│ 7. دفع الفروع والـ Tag إلى Remote            │ ──> git push origin develop main <tag>
└──────────────────────┬───────────────────────┘
                       ▼
┌──────────────────────────────────────────────┐
│ 8. متابعة الـ Workflow ومعالجة أي أخطاء      │ ──> GitHub Actions API → verify deployment
└──────────────────────────────────────────────┘
```

---

## 🛠️ Step 1: Version Bumping Protocol

Whenever preparing a release, update the following files synchronously:

1. **`pubspec.yaml`**:
   Follow Semantic Versioning (`MAJOR.MINOR.PATCH+BUILD`):
   - **Patch release** (Bug fixes, audio playback tweaks, layout adjustments): `1.0.19+7` ➔ `1.0.20+8`
   - **Minor release** (New surahs, reciters, player features, new screens): `1.0.19+7` ➔ `1.1.0+8`
   - **Major release** (Architectural overhaul, major breaking changes): `1.0.19+7` ➔ `2.0.0+8`

2. **`lib/core/constants/app_constants.dart`**:
   ```dart
   static const String appVersion = '<version>';       // e.g. '1.0.20'
   static const String appReleaseDate = '<DD-MM-YYYY>'; // e.g. '05-11-2026'
   ```

3. **`distribution/whatsnew/`** (Used for Google Play Store release notes):
   - `distribution/whatsnew/whatsnew-ar-SA`: Arabic release summary.
   - `distribution/whatsnew/whatsnew-en-US`: English release summary.

---

## 🌿 Step 2: GitFlow Branching & Commit Sequence

```bash
# 1. Switch to develop and pull latest changes
git checkout develop
git pull origin develop

# 2. Create release branch
git checkout -b chore/fh32000/rattil/release-v<version>

# 3. Stage and commit version bumps
git add pubspec.yaml lib/core/constants/app_constants.dart distribution/whatsnew/
git commit -m "chore(release): bump version to v<version> for release"

# 4. Push release branch
git push -u origin chore/fh32000/rattil/release-v<version>

# 5. Merge release branch into develop
git checkout develop
git pull origin develop
git merge --no-ff chore/fh32000/rattil/release-v<version> -m "Merge branch 'chore/fh32000/rattil/release-v<version>' into develop"
git push origin develop

# 6. Promote develop into main
git checkout main
git pull origin main
git merge --no-ff develop -m "Merge branch 'develop' into main for release v<version>"

# 7. Create annotated tag on main
git tag -a "v<version>" -m "Release v<version> (Build <build_num>)"

# 8. Push main and tag to trigger GitHub Actions
git push origin main
git push origin v<version>

# 9. Return to develop
git checkout develop
```

*Tip: You can alternatively execute `bash scripts/release.sh --patch -y` (or with explicit `-v <ver> -b <build> -m "<notes>"`), which automates steps 2-9 with safety checks.*

---

## ☁️ Step 3: Cloud GitHub Actions Pipeline Architecture

Pushing tag `v*` automatically triggers [`.github/workflows/google_play_release.yml`](file:///.github/workflows/google_play_release.yml):
1. **Runner Environment**: Ubuntu latest with 4GB swap space and free runner disk space (~30GB).
2. **Tools**: Temurin Java 17, Gradle Cache, Flutter SDK stable.
3. **Keystore Resolution**:
   - Secrets `ANDROID_KEYSTORE_BASE64` and `KEY_PROPERTIES` are safely decoded.
   - Keystore files are populated across candidate paths (`android/keystore/release.jks` and `android/app/keystore/release.jks`).
   - `android/app/build.gradle.kts` dynamically checks multiple candidate paths to ensure 100% build reliability.
4. **Automated Testing**: Runs unit & widget test suite (`flutter test`).
5. **Signed Builds**:
   - `flutter build appbundle --release` (Google Play Store AAB).
   - `flutter build apk --release` (GitHub Release standalone APK).
6. **Deployment**:
   - Uploads to Google Play Console (production track by default for tags).
   - Transient 503 retry and mandatory verification step.
   - Generates GitHub Release with AAB, APK, and SHA-256 checksums.

---

## 🔍 Step 4: Live Workflow Monitoring & Failure Triage (MANDATORY)

> [!IMPORTANT]
> **After pushing the release tag, you MUST monitor the triggered workflow until completion.**

### 4.1 — Discover the Triggered Workflow Run

Query the GitHub API via Python:

```python
import urllib.request, json

repo = "fh32000/rattil-mobile"
req = urllib.request.Request(
    f"https://api.github.com/repos/{repo}/actions/runs?per_page=5",
    headers={"User-Agent": "Antigravity-Agent"}
)
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode())
    for run in data.get("workflow_runs", []):
        if run["head_branch"] == "v<version>":
            print(f"Run ID: {run['id']} | Status: {run['status']} | URL: {run['html_url']}")
```

### 4.2 — Poll Progress Periodically

Use the Antigravity `schedule` tool (e.g. `DurationSeconds: 60`) instead of busy waiting loops:

```python
import urllib.request, json

req = urllib.request.Request(
    f"https://api.github.com/repos/fh32000/rattil-mobile/actions/runs/<run_id>/jobs",
    headers={"User-Agent": "Antigravity-Agent"}
)
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode())
    for job in data.get("jobs", []):
        print(f"Job: {job['name']} | Status: {job['status']} | Conclusion: {job['conclusion']}")
        for step in job.get("steps", []):
            if step.get("status") == "in_progress":
                print(f"  ⏳ In Progress Step: {step['name']}")
```

Outcome handling:
- `status == "in_progress"` / `"queued"`: Schedule next check.
- `status == "completed"` and `conclusion == "success"`: Verify deployment and print success report.
- `status == "completed"` and `conclusion == "failure"`: Triage errors and apply fixes.

### 4.3 — Triage Protocol on Failure

#### 🔴 Category A — Code / Build / Configuration Error (Agent fixes automatically):
1. **Gradle Signing / Keystore not found**:
   - Ensure `android/app/build.gradle.kts` uses multi-candidate path resolution for `storeFile`.
   - Ensure `android/.gitignore` whitelists `!key.properties`, `!app/key.properties`, `!keystore/*.jks`, `!app/keystore/*.jks`.
2. **Build Dependency Validation Failure**:
   - Always include `--android-skip-build-dependency-validation` in both AAB and APK build steps.
3. **Duplicate Google Play Version Code**:
   - Increment `versionCode` (e.g. `1.0.20+8` ➔ `1.0.21+9`).
4. **GitFlow Retrigger**:
   - Branch `fix/fh32000/rattil/<issue-desc>` from `develop`.
   - Commit fixes and bump build number.
   - Merge `--no-ff` into `develop`, merge `develop` `--no-ff` into `main`.
   - Tag and push new version tag.

#### 🟡 Category B — External / Credentials Intervention (Developer action needed):
- Invalid/missing `GOOGLE_SERVICES_JSON` or `PLAY_STORE_JSON_KEY` in GitHub Repository Secrets / Variables.
- Expired or insufficient Google Play Console / Google Cloud Service Account permissions.
- Report clearly to the user with exact instructions on what secret or permission needs updating.

---

## 💻 Step 5: Local Release Build (On-Demand Only)

Run ONLY if explicitly instructed by the developer:
```bash
bash scripts/build_release.sh --local
```
Artifacts are generated into `releases/` (which is git-ignored).

