# Prince Glow Android build

`.github/workflows/prince-android.yml` builds the Prince Glow customer app (Flutter, `apps/mobile-app` in the private `manishonc/prince-mono-repo`), uploads it to Google Play with an automatic **What's new**, and puts the APK and AAB on a release of the private monorepo. Android only; the app has no iOS build.

## What a run does

1. Checks out the monorepo at `ref` (default `main`), with full history.
2. **Version**: version name from `pubspec.yaml` (or the `version` input for a release), **versionCode = `PRINCE_VERSION_CODE_BASE` (100) + run number**, so every build has a new, higher code and Play accepts it. Builds in the field before this were all `1.0.0+8`.
3. **What's new**: the commits that touched `apps/mobile-app` since the last build, cleaned up (`feat(mobile):` prefixes and `(#65)` numbers dropped, chores/docs/tests left out), cut to whole lines under Play's 500-character limit. The last build's commit is read from `build-info.txt` on the monorepo's `android-latest` release. Type your own text in the `whats_new` input to override it. The text never appears in this public log.
4. Builds a release **AAB** (for Play) and a universal **APK** (for side-loading) with `--dart-define-from-file=config/prod.json`, signed with the release keystore committed in the monorepo (`apps/mobile-app/android/app/prince_glow_app.keystore`).
5. Uploads the AAB to the chosen Play **track** (`alpha` = **Closed testing** by default) with the What's new text. Status is **`draft`** by default, because Play only accepts draft releases while the app itself is still a Draft app: open Play Console → Testing → the track and press roll out. Once the app is out of Draft, set the repo variable `PRINCE_PLAY_STATUS=completed` and uploads go live on their own.
6. Publishes `PrinceGlow-<version>-<code>.apk` / `.aab`, `SHA256SUMS.txt` and `build-info.txt` to the monorepo's rolling `android-latest` prerelease (and `android-v<version>` for `kind=release`), with the What's new in the notes. Same R2 fast-download mirror as the Ariva builds, under `prince/`.

With the default track (`alpha`), the same build is then added as a draft to every track in `PRINCE_PLAY_EXTRA_TRACKS` (default `Group testers`, the closed track for the princeglow-app Google Group), by `scripts/play-add-to-tracks.py`. Names match Play Console's, case-insensitively; a wrong name fails the run and lists the real ones. A build sent by hand to another track goes to that track only.

| Track input | Play Console name |
|---|---|
| `internal` | Internal testing |
| `alpha` | Closed testing |
| `beta` | Open testing |
| `production` | Production |
| `none` | no Play upload, release only |

## Triggers

- **Automatic**: `.github/workflows/mobile-android-build.yml` in the monorepo sends `repository_dispatch` `prince-android-build` here on every push to `main` that touches `apps/mobile-app/**` (needs `PRINCE_BUILDS_DISPATCH_TOKEN` there, see below).
- **By hand**: Actions → *Prince Glow Android build* → Run workflow.

## One-time setup

Secrets on **this** repo (`manishonc/ariva-builds`):

| Secret | What |
|---|---|
| `PRINCE_SOURCE_TOKEN` | Fine-grained PAT on `manishonc/prince-mono-repo` only: **Contents: Read and write** (checkout + creating releases). |
| `PRINCE_PLAY_SERVICE_ACCOUNT_JSON` | The JSON key of a Google Cloud service account invited in Play Console → Users and permissions, with *Release apps to testing tracks* (and *Release to production* if you want that) on the Prince Glow app. Without it the build still runs and skips the Play upload. |

Secret on the **monorepo** (`manishonc/prince-mono-repo`):

| Secret | What |
|---|---|
| `PRINCE_BUILDS_DISPATCH_TOKEN` | Fine-grained PAT on `manishonc/ariva-builds` only: **Contents: Read and write** (that is what `repository_dispatch` needs). Without it the trigger skips and you run builds by hand. |

Optional repo variables here: `PRINCE_PLAY_TRACK` (default `alpha`, closed testing), `PRINCE_PLAY_EXTRA_TRACKS` (comma-separated, default `Group testers`), `PRINCE_PLAY_STATUS` (default `draft`), `PRINCE_PLAY_LANG` (What's new language, default `en-US`; must be a language of the store listing), `PRINCE_VERSION_CODE_BASE` (default `100`), `PRINCE_FLUTTER_VERSION` (Flutter version; default `3.47.9`, the newest that accepts the app's Gradle 8.14.3. Flutter 3.50 needs Gradle 9.3.1).

## Gotchas

- The first Play upload must have been done by hand (it was: internal testing, Dec 2026) before the API can upload. Done.
- Closed testing must be unlocked in Play Console (privacy policy, Data safety, category/contact done) and have testers (a Google Group or email list) for the draft release to be rolled out to anyone.
- Play rejects a versionCode it has seen. If a hand-built AAB ever goes up with a higher code, raise `PRINCE_VERSION_CODE_BASE` above it.
- The keystore and its passwords are committed in the monorepo's `build.gradle.kts`. It works, but anyone with read access to the monorepo can sign as Prince Glow. If Play App Signing is on, a later clean-up is to make a new upload key, register it in Play, and move it into secrets like `messages.yml` does.
