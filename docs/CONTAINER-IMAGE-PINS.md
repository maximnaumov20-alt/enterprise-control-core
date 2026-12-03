# Container image pinning

**Last verified:** 2026-12-01  
**Purpose:** Make container build inputs reproducible and prevent mutable image tags from silently changing the selected image.

All listed digests were read from the corresponding official Docker Hub tag metadata on 2026-12-01. The Docker Hub tag metadata reports multi-platform image-index digests, so Docker can select the appropriate platform manifest while the index reference remains immutable.

## Pinned images

| Usage | Human-readable tag | Immutable image reference | Official tag metadata |
|---|---|---|---|
| API build base | `python:3.12-slim` | `python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` | [Docker Hub](https://hub.docker.com/v2/repositories/library/python/tags/3.12-slim) |
| Frontend build base | `node:26-alpine` | `node:26-alpine@sha256:6bd9ab43c0ec0190ca7b2d193906cb8b7edf6e7f4afa43ddeccd6452710bffb5` | [Docker Hub](https://hub.docker.com/v2/repositories/library/node/tags/26-alpine) |
| Frontend runtime | `nginx:1.31-alpine` | `nginx:1.31-alpine@sha256:7fc0fb4af7bf006aeb31aea88069976060f8f0a0a86b667126742cc17f4e31ae` | [Docker Hub](https://hub.docker.com/v2/repositories/library/nginx/tags/1.31-alpine) |
| PostgreSQL service | `postgres:16-alpine` | `postgres:16-alpine@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d` | [Docker Hub](https://hub.docker.com/v2/repositories/library/postgres/tags/16-alpine) |
| Redis service | `redis:7-alpine` | `redis:7-alpine@sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe` | [Docker Hub](https://hub.docker.com/v2/repositories/library/redis/tags/7-alpine) |
| Trivy scanner | `aquasec/trivy:0.58.2` | `aquasec/trivy:0.58.2@sha256:665030f4d33a82c1e8d9d5e0453365842236723c1ee5cc3becca698268e66a56` | [Docker Hub](https://hub.docker.com/v2/repositories/aquasec/trivy/tags/0.58.2) |
| Syft SBOM generator | `anchore/syft:v1.18.1` | `anchore/syft:v1.18.1@sha256:b8c170b8e51bfc4779ec3ef4399942c57290f5ce76a9c3af564c9d00d4946a6b` | [Docker Hub](https://hub.docker.com/v2/repositories/anchore/syft/tags/v1.18.1) |
| ZAP baseline scanner | `zaproxy/zap-stable` | `zaproxy/zap-stable@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c` | [Docker Hub image index](https://hub.docker.com/layers/zaproxy/zap-stable/latest/images/sha256-5ca82326d46caeb263d64ace43af453219ba1c86375017d079b315680e24e2d7) |

The immutable references are applied in the root and frontend Dockerfiles, `docker-compose.yml`, and `.github/workflows/security.yml`.

## Update procedure

1. Select an explicitly reviewed upstream release tag. Do not silently follow `latest` or a floating major/minor tag.
2. Read the official registry's manifest-list/index digest and record the source URL, tag, digest and verification date.
3. Review upstream release notes and image provenance/signatures where available; scan the candidate image before changing the pin.
4. Update the digest and this inventory together in one pull request.
5. Run the full CI build, Compose smoke test and container vulnerability scan on the exact PR head.
6. Review the resulting SBOM and dependency/licence changes before merge.

A digest pin guarantees which image content is selected; it does not guarantee that the image is secure or current. Schedule controlled updates and vulnerability review. Do not remove digest pins merely to make builds follow upstream changes automatically.
