# Ariva API image

`api.ariva.cloud` runs on Dokploy. Building its image there took 27 minutes, nearly all of it
writing to the server's disk. `api-image.yml` builds it on a GitHub runner instead, and the server
only pulls the result.

1. A push to `main` of `manishonc/ariva` that touches the API sends `api-image-build` here
   (`.github/workflows/api-image.yml` there).
2. This repo builds `apps/api/deployment/Dockerfile` and pushes `ghcr.io/manishonc/ariva-api-server:sha-<commit>`.
3. It tries that image: no `.env` file inside, the API starts and answers `/health`, an email can be rendered.
4. Only then does `:main` move to it, and Dokploy is asked to redeploy. If anything fails, the running version stays.

## Private image, public log

The image holds the API's code, so unlike the VideoEngine images **the package must stay private**.
Every run asks for the package the way a stranger would, and stops before the build if that works.
The build's output is not shown when it fails, only the step: repeat the build in a checkout with
`docker build -f apps/api/deployment/Dockerfile .`.

The image is pushed with the secret `GHCR_TOKEN`, not with this repo's own token. A package first
pushed by the repo itself becomes public like the repo (the empty `ariva-api` package is from
trying that), and a public repo with access to a private package shares it with its forks. So
do not give this repo access in the package's settings either.

## Tags

- `:main` is the live version, the one Dokploy pulls.
- `:sha-<commit>` is fixed for every build. **Roll back** by setting Dokploy's image to one of them.
- `:buildcache` is the layer cache. It also keeps the layer with the installed packages the same
  from build to build, so the server downloads it again only when the packages change.
- `:visibility-check` is an empty image for the check above.

## Try a branch

Put a branch, tag or commit of `manishonc/ariva` into `api/REF` on a `manish/**` or `claude/**` branch
and push. It is built and tried, and gets its `:sha-` tag, but never becomes `:main`.

## Setup

| Where | What |
|---|---|
| Secret here: `ARIVA_SOURCE_TOKEN` | Already there, the other Ariva builds use it. |
| Secret here: `GHCR_TOKEN` | A classic GitHub token of `manishonc` with only `write:packages` (fine-grained tokens do not work with packages). |
| Secret here: `DOKPLOY_API_DEPLOY_HOOK` | The deploy webhook URL of `ariva-api` (Dokploy → Ariva → ariva-api → Deployments). Without it the redeploy is skipped. |
| Secret on `manishonc/ariva`: `ARIVA_BUILDS_TOKEN` | Already there, it sends the `repository_dispatch`. |
| Dokploy → ariva-api → General → Provider | **Docker**, image `ghcr.io/manishonc/ariva-api-server:main`, registry URL `ghcr.io`, user `manishonc`, password: a classic GitHub token with only `read:packages`. Autodeploy stays on, the webhook needs it. |

Set the secret only after the provider is switched: before that, the webhook would start a build on
the server. To go back to building on the server, set the provider to GitHub again.
