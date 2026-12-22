# platform-app

An order desk for a small shop, with a security pipeline around it. The point of the project is how a change gets from a commit to production on AWS.

The AWS infrastructure lives in [platform-infra](https://github.com/TashdidAlam/platform-infra).

**Status:** in progress. The app, the pull request checks and the signed release are done. The AWS deployment comes next.

## The app

- **Orders** move from new to packed to shipped, or get cancelled. Every order keeps its history.
- **Products** have a price and a stock. An order and its stock change are one DynamoDB transaction, so stock can't go below zero, and cancelling puts it back.
- **Today** shows the orders and revenue of the day, the sales of the last 7 days and products that run low. Days are in UTC.
- **Logs** are JSON, one line per request with a request ID, route, status and duration. They contain no user input.

It is one FastAPI container with plain HTML, CSS and JavaScript. There is no login, so use test data only.

## Run it locally

You need Docker.

```sh
docker compose up --build
```

Open http://localhost:8080. Add the sample products on the Products page, then place an order. The data goes to DynamoDB Local, so no AWS account is needed.

| Path | What it does |
|---|---|
| `/` | Web page |
| `/orders`, `/orders/{id}`, `/orders/{id}/status` | List, create and read orders, change their status |
| `/products`, `/products/{id}/restock`, `/products/samples` | List and create products, add stock, add sample products |
| `/summary` | Figures for the Today page |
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
| Image build and scan | Docker, Syft, Grype | A container that does not start, or a critical vulnerability that has a fix |

The merge rules are in [.github/rulesets/main.json](.github/rulesets/main.json). Actions and images are pinned to a commit SHA or digest, and Dependabot proposes the updates.

## Release

Every merge to `main` runs [release.yml](.github/workflows/release.yml):

1. Build the image once, start it, write its SBOM with Syft and scan that with Grype. This job has no access to AWS.
2. Push the same image to Amazon ECR, sign it with Cosign and attach the SBOM. The job logs in to AWS and Sigstore with short-lived GitHub tokens, so there are no stored keys.
3. Verify the signature and the SBOM against this repository and workflow.

Deployments use the image digest, not a tag.
