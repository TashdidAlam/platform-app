# platform-app

A small Orders API with a security pipeline around it. The app is simple on purpose: the point of the project is how a change gets from a commit to production on AWS.

The AWS infrastructure lives in [platform-infra](https://github.com/TashdidAlam/platform-infra).

**Status:** in progress. The app and the pull request checks are done. The signed release pipeline and the AWS deployment come next.

## Run it locally

You need Docker.

```sh
docker compose up --build
```

Open http://localhost:8080. Orders go to DynamoDB Local, so no AWS account is needed.

| Path | What it does |
|---|---|
| `/` | Web page to list and add orders |
| `/orders` | List, create and read orders |
| `/health` | Health check |
| `/version` | Running commit and environment |
| `/chaos/error`, `/chaos/slow` | Fail or respond slowly on purpose; only with `CHAOS_ENABLED=true` |

## Run the tests

You need [uv](https://docs.astral.sh/uv/).

```sh
uv run pytest
```

## Pull request checks

| Check | Tool | Blocks the merge on |
|---|---|---|
| Unit tests and lint | pytest, Ruff | Any failure |
| Code scan | CodeQL | High or critical security alerts, or errors |
| Secret scan | Gitleaks | Any secret in the Git history |
| Dependency review | GitHub dependency review | A new dependency with a moderate or worse vulnerability |

The merge rules are in [.github/rulesets/main.json](.github/rulesets/main.json). Actions and images are pinned to a commit SHA or digest, and Dependabot proposes the updates.
