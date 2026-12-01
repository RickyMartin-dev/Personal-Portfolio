# Project Commands

## View the site locally

The portfolio is static. Python 3 is the only requirement to serve it; no npm install, backend process, `.env`, or AWS credentials are needed:

```bash
./scripts/dev.sh
# Visit http://127.0.0.1:8000
```

Without `CHATBOT_API_ENDPOINT`, the chatbot shows an under-construction notice and sends no network requests. Production activation and publishing checks are described in [delivery architecture](architecture.md#delivery-and-monitoring). To preview the active client locally, build with a test HTTPS `/chat` endpoint and mock its responses in Playwright.

## Install tools for the full test suite

The test suite checks the FastAPI source with mocked AWS clients, builds the static Pages artifact, and runs Playwright browser tests. It does not call AWS or require credentials.

```bash
./scripts/setup-local.sh
./scripts/test.sh
```

Requirements: Python 3.12, Node.js 22+, npm, and the Chromium browser downloaded by Playwright. Terraform validation runs when Terraform 1.10+ is installed; GitHub Actions validates both Terraform roots on pull requests. Docker and AWS CLI are not required for these checks.

Run a suite individually:

```bash
(cd backend && .venv/bin/python -m pytest tests ../frontend/tests/python)
(cd frontend && npm run test:e2e && npm run test:e2e:chatbot)
python3 frontend/build.py
```

The static builder copies `frontend/index.html`, pages, styles, scripts, and site images into `frontend/dist/`. It excludes Terraform, docs, tests, starter tools, and local references. With no `CHATBOT_API_ENDPOINT`, it omits the chat client/config and keeps the notice. Set a validated HTTPS `/chat` URL to generate the public client config and add its origin to the page CSP. The contact form uses the built-in public Web3Forms key; set `WEB3FORMS_KEY` to override it or to `off` for a direct email link.

## GitHub Pages deployment

- For the pull request quality gate and release routing behavior, see [delivery architecture](architecture.md#delivery-and-monitoring). Checks run without AWS credentials or remote Terraform state.
- Work on a short lived branch and open a pull request to `develop`; do not push directly to `develop`. Verify that GitHub's `develop` branch rule requires pull requests and `Quality checks / merge-gate`, while blocking force pushes and deletion. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the policy setup and deployment sequence.
- AWS credentials are short-lived OIDC sessions; `AWS_ROLE_ARN` and `TF_STATE_BUCKET` are non-secret repository variables. No static AWS keys are stored in GitHub.
- Configure GitHub Pages to use **GitHub Actions**. The contact form uses the built-in public Web3Forms key; the optional `WEB3FORMS_KEY` secret overrides it, and `off` switches to the direct email link.

The GitHub repository default is `develop`, and the `github-pages` environment permits only that branch. A historical Pages workflow file remains on `main`, but GitHub Actions marks it inactive and the environment blocks main-branch deployment.

## Backend and AWS infrastructure

The `backend/` FastAPI/LangGraph code and Terraform roots deploy the assistant, its private S3 document source, S3 Vectors-backed Bedrock Knowledge Base, and S3-triggered sync path. The stack uses a $5 account-wide budget alert, 1,000-request monthly quota, and limited logs. The website never receives provider credentials. See [`deployment-and-costs.md`](deployment-and-costs.md) for cost and cutover steps, and [`future-rag-plan.md`](future-rag-plan.md) for the upload and indexing guide.

## Project workflow

```bash
./scripts/project start --task "Describe the task"
./scripts/project orient --task "Describe the task" --json
./scripts/project metrics
./scripts/project provider-smoke
./scripts/project catchup --target ../another-repo --json
./scripts/project recall "relevant past work"
./scripts/project check
./scripts/project release-check
./scripts/project finish --summary "Sanitized outcome"
```

`start` refreshes ignored local context and the task checkpoint. If this checkout has no configured custom Git hooks path or active native hooks, it may set the local `core.hooksPath` to `.githooks`; the hook status is reported. Session hooks are local provider configuration, require provider trust, and do not call AWS or a model. Cursor cloud agents may not run the startup hook, so `AGENTS.md` remains the fallback.

`catchup` is a bounded, read-only inventory for an existing repository. `recall` searches a bounded set of Git subjects and canonical Markdown in this repository; it excludes ignored `resources/`, local state, and external services. `$update-repo` / `/update-repo` and `$update-project-logic` / `/update-project-logic` are agent workflows, not hosted services: they use current official sources when invoked and record dated research under `docs/research/`.

`orient` is the prompt-hook path for Codex and Claude Code. It accepts `--task-stdin` so prompt text is not exposed in a process argument, returns bounded history and due-review context, and does not write the prompt to disk. `metrics` reads local Codex-only measurements in ignored `.agent-state/metrics/`; it can report token fields and turn timing but cannot report dollar cost or the public chatbot's AWS usage. Use `./scripts/project metrics disable|enable|clear` to control or erase collection. None of these commands calls AWS, sends metrics elsewhere, or adds infrastructure. The prompt context can add a small, bounded input to your local coding-agent request.

`provider-smoke` runs only `codex --version` and `claude --version` when available and validates the checked-in hook manifests. It does not start a provider session or make a model/API request. `python3 scripts/benchmark-onboarding.py` measures the read-only catch-up inventory using a disposable synthetic repository; it does not touch a real adopter project.

Use `.agent-state/second-brain-checkpoint.md` for the active task handoff and keep secrets, customer data, and raw external payloads out of the archive. Portfolio application checks remain those listed above and in `./scripts/test.sh`; the starter check does not replace UI, backend, or Terraform verification.
