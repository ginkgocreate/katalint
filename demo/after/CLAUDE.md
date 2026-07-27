# CLAUDE.md

Guidance for coding agents working in the shopcart repository.

## What this service is

shopcart owns the cart and checkout flow: a FastAPI front door (`src/api/`),
a service layer (`src/services/`), a repository layer (`src/repositories/`),
and a worker process (`src/worker/`).

## Style and formatting

Style is enforced by tooling, not by this file. Do not restate formatting
rules here.

- Formatter and linter config: [pyproject.toml](pyproject.toml)
- Run everything with `make lint`

If `make lint` passes, the style is correct.

## Commands

| Task | Command |
| --- | --- |
| Run the service | `make dev` |
| Run the tests | `make test` |
| Run linters and formatters | `make lint` |
| Build the container | `make build` |

## Layering rule

The API layer stays thin. Business logic lives in `src/services/`. Database
access lives in `src/repositories/`. Do not skip a layer: an API handler must
not import from `src/repositories/`.

Repositories are injected, so tests can substitute fakes. See
[docs/architecture/layering.md](docs/architecture/layering.md).

## Money and correctness invariants

These have caused production incidents. Treat them as hard constraints.

- The idempotency key check in `src/services/checkout.py` must stay. Removing
  it caused duplicate charges (incident 2025-11-04).
- Tax rounding is defined in
  [docs/architecture/pricing.md](docs/architecture/pricing.md). Do not change
  rounding behaviour without a finance sign-off.
- Do not add a blocking network call inside the checkout request path; put it
  in `src/worker/`.
- The worker has its own test suite: `make test-worker`. Run it when you touch
  a shared dependency.
- `tests/fixtures/discount_cases.json` is the shared expectation set for money.
  A change in pricing behaviour goes into that fixture first and into the code
  second; a refactor that claims to preserve behaviour must leave it untouched.

## Database changes

Migrations live in `migrations/` and are generated with Alembic. Never edit an
applied migration; add a new one with a downgrade path. Details in
[docs/architecture/migrations.md](docs/architecture/migrations.md).

## Secrets

Secrets come from the environment. Never write a token, password, or card
number into the repository or into a log line.

## Reference docs

- Contribution and PR process: [CONTRIBUTING.md](CONTRIBUTING.md)
- Testing conventions: [docs/architecture/testing.md](docs/architecture/testing.md)
- Logging conventions: [docs/architecture/logging.md](docs/architecture/logging.md)
