---
name: rattil-release-automation
description: >-
  Standard operating procedure for release lifecycle, version bumping, signing, and GitHub Actions
  automated deployment for the Rattil Mobile Quran learning app (Google Play AAB & GitHub Releases APK).
  Activate whenever the user requests building, preparing, releasing, or deploying Rattil.
---

# Rattil Mobile Release Automation Skill 🚀📖

This skill guides AI agents through the complete, safe, and automated release lifecycle of the **ورتِّله (Rattil Mobile)** Flutter application.

---

## 🎯 Core Principles & Architecture

1. **Repository-Contained Signing**:
   - Keystore: `android/keystore/release.jks` (Private Key Alias: `rattil`, Password: `rattil123`).
   - Signing Properties: `android/key.properties` (and mirror `android/app/key.properties`).
   - Keystore resolution in `android/app/build.gradle.kts` automatically handles both `rootProject` and `project` relative paths.
2. **Cloud CI/CD First (GitHub Actions)**:
   - Primary release mechanism is GitHub Actions triggered by annotated Git tags (`v*`) or manual `workflow_dispatch`.
   - Track tag conventions:
     - `v<version>` → **production**
     - `v<version>-alpha.<build>` → **alpha**
     - `v<version>-beta.<build>` → **beta**
     - `v<version>-internal.<build>` → **internal**
   - Workflow file: `.github/workflows/google_play_release.yml`.
   - **Auto-Increment Guard**: Before every build, `.github/scripts/resolve_next_version.py` queries Google Play Developer API and Git tags. If `pubspec.yaml`'s build number is `<=` the highest uploaded Play Store `versionCode` (or tag build), CI automatically increments the patch version and build number (and commits `[skip ci]` on branch runs) so duplicate versions are never uploaded.
   - Releases produce both **AAB** (for Google Play Console) and **APK** (for direct GitHub Releases).
3. **Automated Release Runner**:
   - `scripts/release.sh`: Handles version bumping, track selection (`--alpha`, `--beta`, `--internal`, `--production`), tag generation, gitflow merges, and pushing to remote. Always bump at least `--patch` or `--build-only` whenever releasing new edits.

---

## 📋 Release Execution Lifecycle (Step-by-Step)

```
┌────────────────────────────────────────┐
│ 1. فحص النسخة الحالية في pubspec.yaml  │ ──> e.g. 1.0.19+7
└──────────────────┬─────────────────────┘
                   ▼
┌────────────────────────────────────────┐
│ 2. رفع الإصدار (Patch/Minor/Build)     │ ──> e.g. 1.0.20+8
└──────────────────┬─────────────────────┘
                   ▼
┌────────────────────────────────────────┐
│ 3. التحقق من مفاتيح التوقيع المحفوظة   │ ──> android/key.properties
└──────────────────┬─────────────────────┘
                   ▼
┌────────────────────────────────────────┐
│ 4. دمج التعديلات وإنشاء Tag الإصدار    │ ──> git tag -a "v1.0.20"
└──────────────────┬─────────────────────┘
                   ▼
┌────────────────────────────────────────┐
│ 5. دفع الفروع والـ Tag إلى GitHub      │ ──> git push origin main v1.0.20
└──────────────────┬─────────────────────┘
                   ▼
┌────────────────────────────────────────┐
│ 6. متابعة تشغيل الـ Workflow سحابياً   │ ──> GitHub Actions Run Monitoring
└────────────────────────────────────────┘
```

---

## 🛠️ Step 1: Version Bumping (`pubspec.yaml`)

Update `version` in `pubspec.yaml` following Semantic Versioning (`MAJOR.MINOR.PATCH+BUILD`):
- **Patch release**: `1.0.19+7` ➔ `1.0.20+8`
- **Minor release**: `1.0.19+7` ➔ `1.1.0+8`
- **Build bump only**: `1.0.19+7` ➔ `1.0.19+8`

---

## 🔑 Step 2: Keystore & Signing Verification

Rattil stores its production signing keys directly within the repository structure:
- **Keystore**: `android/keystore/release.jks`
- **Config**: `android/key.properties`:
  ```properties
  storePassword=rattil123
  keyPassword=rattil123
  keyAlias=rattil
  storeFile=keystore/release.jks
  ```
- **Firebase Android**: `android/app/google-services.json`
- **Google Play Publishing Secret (GitHub Actions)**:
  - `PLAY_STORE_JSON_KEY`: Service account credentials for Google Play Developer API (internal/production tracks).

---

## 🌿 Step 3: GitFlow Promotion & Tagging Sequence

Follow standard GitFlow with explicit merge commits:

```bash
# 1. Update version and commit on working branch
git add pubspec.yaml android/key.properties
git commit -m "chore(release): bump version to v<version>+<build>"

# 2. Merge to main (--no-ff)
git checkout main
git pull origin main
git merge --no-ff develop -m "Merge branch 'develop' into main for release v<version>"

# 3. Create Annotated Release Tag
git tag -a "v<version>" -m "Release v<version> (Build <build>)"

# 4. Push main and tag to trigger GitHub Actions
git push origin main
git push origin "v<version>"
```

Alternatively, use the built-in automated script:
```bash
bash scripts/release.sh --patch -y
```

---

## ☁️ Step 4: GitHub Actions Workflow Execution

Pushing the `v*` tag triggers `.github/workflows/google_play_release.yml`:
1. Reclaims runner disk space.
2. Checks out code and prepares Java 17 + Flutter SDK.
3. Decodes environment and verifies repository keystore and `key.properties`.
4. Runs `flutter test`.
5. Compiles signed `app-release.aab` and `app-release.apk`.
6. Uploads build artifacts to the run.
7. Deploys AAB to Google Play Console (`woostore.dev.rattil`).
8. Publishes GitHub Release with AAB and APK attachments.

---

## 🔍 Step 5: Post-Release Workflow Monitoring & Failure Triage

Monitor the workflow run until conclusion:
- **API URL**: `https://api.github.com/repos/fh32000/rattil-mobile/actions/runs`
- **Status check**: Ensure all steps complete with `conclusion: success`.
- **Google Play Deployment Verification**: Confirm `upload-google-play` reports `Edit committed successfully`.

---

## 💻 Step 6: Local Release Build (Offline Fallback)

If explicitly ordered to build locally:
```bash
flutter build appbundle --release --android-skip-build-dependency-validation
```
Artifact output: `build/app/outputs/bundle/release/app-release.aab`.
