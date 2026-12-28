# ariva-builds

Public build runner for Ariva (and the Prince Glow Android app, see [`prince/README.md`](prince/README.md)). It contains **no app code** — workflows check out the private `manishonc/ariva` repo with a token, build, and publish the results back to *that* repo's releases. It exists only because public repos get free GitHub-hosted runner minutes (private-repo macOS minutes bill at 10x).

It also builds the Docker images of VideoEngine (`manishonc/VideoEngine`, a separate private platform). Those workflows are `videoengine-*.yml` and push to a public GHCR package; see [`videoengine/README.md`](videoengine/README.md).

| Workflow | Builds | Triggered by |
|---|---|---|
| `desktop.yml` | macOS desktop app (DMG/zip) → `desktop-latest` / `desktop-v*` | `repository_dispatch` `desktop-build` from the private repo, or Run workflow |
| `android.yml` | Android APK of `apps/mobile` (Expo) → `android-latest` / `android-v*` | `repository_dispatch` `android-build` from the private repo, or Run workflow |
| `messages.yml` | Ariva Messages APK (`apps/messaging/android`, native Kotlin SMS app) → `messages-latest` / `messages-v*` | `repository_dispatch` `messages-build` from the private repo, or Run workflow |
| `ios.yml` | Native iOS app (`apps/ios`, SwiftUI): builds it and runs its tests on the iOS Simulator. Nothing is shipped; logs and screenshots go to the `ios-sim-latest` prerelease | `repository_dispatch` `ios-build` from the private repo, Run workflow, or a push to a `claude/**` or `manish/**` branch that touches `ios/` |
| `prince-android.yml` | **Prince Glow** customer app (Flutter, private `manishonc/prince-mono-repo`) → AAB to Google Play (closed testing) with automatic What's new, APK + AAB to the monorepo's `android-latest` / `android-v*` ([details](prince/README.md)) | `repository_dispatch` `prince-android-build` from the monorepo on a push to `main` touching `apps/mobile-app`, or Run workflow |
| `api-image.yml` | Image of the Ariva API (`apps/api`) → **private** `ghcr.io/manishonc/ariva-api-server` (`:main`, `:sha-*`), then Dokploy redeploys `ariva-api` | `repository_dispatch` `api-image-build` from the private repo, Run workflow, or a push to a `claude/**` or `manish/**` branch that touches `api/REF` (tried out, never deployed) ([details](api/README.md)) |
| `videoengine-render.yml` | VideoEngine render worker image → public `ghcr.io/manishonc/videoengine-render` (`:main`, `:sha-*`) | `repository_dispatch` `videoengine-render-build` from VideoEngine, or Run workflow ([details](videoengine/README.md)) |
| `videoengine-agent.yml` | VideoEngine studio agent image → public `ghcr.io/manishonc/videoengine-agent` (`:main`, `:sha-*`) | `repository_dispatch` `videoengine-agent-build` from VideoEngine, or Run workflow ([details](videoengine/README.md)) |

Secret needed: `ARIVA_SOURCE_TOKEN` — fine-grained PAT on `manishonc/ariva` (contents: read & write).

Ariva Messages is signed with the user's **release keystore** (a default SMS app must only ever be updated by the same key), so `messages.yml` also needs `ARIVA_MESSAGES_KEYSTORE_B64` (base64 of the keystore), `ARIVA_MESSAGES_KEYSTORE_PASSWORD`, `ARIVA_MESSAGES_KEY_ALIAS` and `ARIVA_MESSAGES_KEY_PASSWORD`. Optional repo variables: `ARIVA_MESSAGES_CERT_SHA256` (pins the expected signer; the build fails on any other) and `ARIVA_FCM_{APP_ID,PROJECT_ID,API_KEY,SENDER_ID}` (push config; unset = push off).

The iOS workflow is a test run, not a release build. Because this repo's logs are public, `ios.yml` prints only step names and pass/fail; compiler output, test logs and simulator screenshots are packed into `ios-sim-results.tar.gz` on the private repo's `ios-sim-latest` prerelease. It uses no build cache, since a cache here would hold private code. `ios/REF` names the branch or commit of `manishonc/ariva` to test and `ios/MODE` picks how much to run: `kit` (unit tests of the core package, about 2 minutes), `build` (compiles the app and its tests, the quickest way to every compile error), `shots` (builds the app and photographs every screen, without the other tests), `only` (runs the UI tests named in `ios/TESTS`, one per line, such as `DemoUITests/testEditATask`), `full` (unit tests, the app and all UI tests on sample data) or `e2e` (also starts a throwaway API and Postgres on the runner and tests sign-in and sync against it). Groups of names in `ios/TESTS` with an empty line between them, at most four, run side by side on a runner each. `full`, `shots` and `e2e` would take longer than one runner may work, so they are split the same way by themselves: into `flows` (unit tests and the tests that use the app like a person), `light` (photographs in light and with large text), `dark` (photographs in dark) and, for `e2e`, `server`. Each runner adds a file of its own, such as `ios-sim-results-dark.tar.gz`. A run started by a push to a branch puts the branch into the name, `ios-sim-results-<branch>-dark.tar.gz`, so two branches can be tested at the same time.

Releases always land on the **private** repo. The Android (Expo) APK is signed with the stock Expo debug key (same as local builds), so no signing secret is needed; it is for side-loading, not the Play Store.

## Fast downloads (R2 mirror)

GitHub's release-asset host is throttled on some networks (Airtel India measured 6-26 KB/s while the same line pulls 9 MB/s from Cloudflare). So every build also uploads its main file (`.dmg` / `.apk`) to the private Cloudflare R2 bucket `ariva-builds` under `<target>/<version>/<file>`, via `scripts/r2-mirror.sh`. A **7-day signed link** goes into the private release's notes: a visible "⚡ Fast download" line, and a `<!-- r2 <file> <expires> <url> -->` line the Claude builds pane reads. The links are masked in this repo's public logs and are never written anywhere else. The GitHub release stays the source of truth: the pane falls back to it when a link is missing, expired or broken.

Secrets on this repo (the step skips cleanly without them):

| Secret | What |
|---|---|
| `R2_ACCOUNT_ID` | Cloudflare account id |
| `R2_ACCESS_KEY_ID` / `R2_SECRET_ACCESS_KEY` | R2 API token, **Object Read & Write on the `ariva-builds` bucket only** (not the app's `ariva-local` / `ariva-prod` keys) |

Optional repo variable `R2_BUCKET` overrides the bucket name. A 30-day lifecycle rule on the bucket keeps it from growing.

## Naming

Every target follows the same pattern, so releases read the same on every platform:

| Thing | Pattern | macOS | Android | Messages |
|---|---|---|---|---|
| Workflow file | `<target>.yml` | `desktop.yml` | `android.yml` | `messages.yml` |
| Workflow name | `Ariva <Platform> build` | Ariva macOS build | Ariva Android build | Ariva Messages build |
| Dispatch event | `<target>-build` | `desktop-build` | `android-build` | `messages-build` |
| Rolling tag (prerelease) | `<target>-latest` | `desktop-latest` | `android-latest` | `messages-latest` |
| Rolling title | `Ariva <Platform> (latest build)` | Ariva macOS (latest build) | Ariva Android (latest build) | Ariva Messages (latest build) |
| Versioned tag | `<target>-v<version>` | `desktop-v0.3.0` | `android-v1.1.0` | `messages-v0.2.0` |
| Versioned title | `Ariva <Platform> <version>` | Ariva macOS 0.3.0 | Ariva Android 1.1.0 | Ariva Messages 0.2.0 |

`<Platform>` is the platform's proper name (macOS, Android, Windows, iOS, Linux), or a separate app's product name (Messages), never a bare "Ariva". Tags keep the short target slug because links and updaters point at them; don't rename an existing tag.

Add new build targets as more workflows here, following the table.
