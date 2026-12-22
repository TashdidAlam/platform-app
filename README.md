# platform-app

An order desk for a small shop, with a security pipeline around it. The point of the project is how a change gets from a commit to production on AWS.

The AWS infrastructure lives in [platform-infra](https://github.com/TashdidAlam/platform-infra).

**Status:** complete. The [first full run](https://github.com/TashdidAlam/platform-app/actions/runs/51144310283) took one commit through staging, a ZAP scan and an approval to production. The AWS environment is only switched on when needed.

```mermaid
flowchart LR
  PR["Pull request<br/>5 checks"] --> B["Build once<br/>SBOM + scan"] --> S["Push to ECR<br/>+ sign"]
  S --> ST["Staging<br/>verify, deploy, test"] --> Z["ZAP scan"] --> G{"Approval"} --> P["Production<br/>same digest"]
```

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

## Deploy

A release continues with [deploy.yml](.github/workflows/deploy.yml). Both environments get the same image digest:

1. **Staging:** verify the signature, update the ECS service, check the running commit and place a test order.
2. **ZAP scan:** a baseline scan of staging. A high-risk alert stops the pipeline.
3. **Production:** waits for approval, then runs the same steps without the test order.

If the new version fails its health check, ECS goes back to the previous one and the job fails.

The AWS platform is switched off between sessions. A release then stops after signing. When the platform is back on, run the Deploy workflow by hand; it takes the newest release unless you give it a digest.

## Blocked on purpose

Each bad change was made on purpose to show that a check stops it. The pull requests are never merged.

| Bad change | Blocked by |
|---|---|
| [User input in a shell command](https://github.com/TashdidAlam/platform-app/pull/2) | CodeQL |
| [A package with known vulnerabilities](https://github.com/TashdidAlam/platform-app/pull/6) | Dependency review |
| [A leaked AWS key](https://github.com/TashdidAlam/platform-app/pull/7) (fake) | Gitleaks |
| [SSH open to the internet](https://github.com/TashdidAlam/platform-infra/pull/5) | Checkov and our own policy |
| [An unsigned image](https://github.com/TashdidAlam/platform-app/actions/runs/51147951347) | Cosign, before staging was touched |
| A version that cannot start | ECS: three failed starts, then a rollback. All 245 test requests during that time succeeded |

## Known limits

- HTTP only and no login, because HTTPS needs a domain first. Use test data only.
- One task per environment. The project shows the pipeline, not high availability.
- The image scan blocks critical vulnerabilities that have a fix. Lower findings are listed in the log.
