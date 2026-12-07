# CLAUDE.md

This file tells Claude Code how to work in the shopcart repository.

## About this project

shopcart is our checkout and cart service. It is a Python service with a
FastAPI front door, a Postgres database, and a small worker process.

Please read this whole file before doing anything.

## Code style

- Use 4 spaces for indentation, never tabs.
- Maximum line length is 88 characters.
- Always put two blank lines between top-level functions.
- Always put one blank line between methods inside a class.
- Do not leave trailing whitespace at the end of a line.
- Files must end with exactly one newline character.
- Use double quotes for strings, not single quotes.
- Use f-strings instead of `%` formatting or `.format()`.
- Sort imports: standard library, then third party, then local.
- Put a blank line between each import group.
- Do not use wildcard imports.
- Do not use relative imports beyond one level.
- Remove unused imports before committing.
- Remove unused variables before committing.
- Do not use `l`, `I`, or `O` as variable names.
- Use `snake_case` for functions and variables.
- Use `PascalCase` for classes.
- Use `UPPER_SNAKE_CASE` for module level constants.
- Prefer list comprehensions over `map` and `filter`.
- Do not use mutable default arguments.
- Always add type hints to public functions.
- Use `Optional[X]` rather than `X | None` for now.
- Keep functions under 50 lines when you can.
- Keep modules under 500 lines when you can.

## Formatting

- We use Black. Run it before you commit.
- We use isort. Run it before you commit.
- We use Ruff. Fix everything it reports.
- Line endings are LF, never CRLF.
- The pyproject.toml already configures all of the above.

## Testing

- We use pytest.
- Test files live in `tests/`.
- Test files are named `test_*.py`.
- Test functions are named `test_*`.
- Use fixtures instead of setup and teardown methods.
- Do not use `unittest.TestCase` in new tests.
- Mock external HTTP calls, never hit the network in tests.
- Keep tests fast.
- Add a test for every bug fix.
- Add a test for every new feature.

## Git

- Branch names look like `feature/short-description`.
- Commit messages use the imperative mood.
- Keep the first line of a commit message under 72 characters.
- Do not commit directly to main.
- Rebase instead of merging when updating a branch.
- Squash fixup commits before opening a PR.
- Do not commit generated files.
- Do not commit `.env` files.
- Do not commit large binary blobs.

## Pull requests

- Open a draft PR early.
- Fill in the PR template.
- Link the related ticket.
- Keep PRs small.
- Ask for review from the code owner.
- Do not merge your own PR without an approval.

## Architecture notes

The service is layered. Follow the existing pattern.

The API layer is thin. Business logic lives in the service layer. Database
access lives in the repository layer. Do not skip layers.

We use dependency injection for the repository layer so tests can swap in
fakes.

Refer to the design doc for the details.

See the architecture diagram for how the pieces fit together.

The pricing rules are described in the pricing spec. Follow it exactly.

There is a migration guide somewhere in the wiki. Check it before changing
the schema.

## Database

- Migrations live in `migrations/`.
- Use Alembic to generate migrations.
- Never edit an applied migration.
- Always add a downgrade path.
- Index foreign keys.
- Do not use `SELECT *` in application code.
- Wrap multi-statement writes in a transaction.

## Error handling

- Raise domain exceptions from the service layer.
- Translate domain exceptions to HTTP errors in the API layer.
- Do not swallow exceptions silently.
- Log at `error` level when you catch something unexpected.
- Include the request id in every log line.

## Logging

- Use the shared structured logger.
- Do not use `print`.
- Do not log secrets.
- Do not log full request bodies.
- Log levels: debug for local only, info for lifecycle, warning for
  recoverable problems, error for failures.

## Security

- Validate all input at the API boundary.
- Never build SQL with string concatenation.
- Never log tokens, passwords, or card numbers.
- Secrets come from the environment, never from the repository.
- Follow the security checklist before releasing.

## Performance

- Avoid N+1 queries.
- Batch database writes when you can.
- Cache the pricing table, it does not change often.
- Do not add a new external call to the checkout hot path.

## Dependencies

- Pin direct dependencies.
- Do not add a dependency without discussing it first.
- Prefer the standard library when it is good enough.
- Check the license before adding anything.

## Documentation

- Update the README when you change a command.
- Update the changelog for user visible changes.
- Add docstrings to public functions.
- Keep docstrings short.

## Deployment

- We deploy from main.
- Deploys are automatic once CI is green.
- Rollback is a revert commit.
- Check the dashboard after deploying.

## Things that went wrong before

- Someone deleted the idempotency key check and we double charged people.
  Do not do that.
- Someone changed the tax rounding and finance noticed a month later. Be
  careful with money math.
- Someone added a blocking call in the request path and latency went up.
- Someone bumped a dependency and broke the worker. Test the worker too.

## Misc

- Ask before doing anything destructive.
- Do not refactor unrelated code in a bug fix PR.
- If you are unsure, do it the usual way.
- Naming should match the style guide.
- Keep the current approach for feature flags.
- If something is unclear, check the docs.
- The team knows the context, ask them.

## Quick reference

Run the service:

```bash
make dev
```

Run the tests:

```bash
make test
```

Run the linters:

```bash
make lint
```

Build the container:

```bash
make build
```
