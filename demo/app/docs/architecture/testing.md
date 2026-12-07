# Testing

- `pytest`, tests under `tests/`, mirroring the `src/` layout.
- `make test` runs everything. `make test-worker` runs only `tests/worker`.
- Repositories are injected, so tests build a `CartRepository` over a plain
  dict rather than mocking a database.
- `tests/fixtures/discount_cases.json` is the shared money expectation set.
  Behaviour changes go there first, then into the code.
- No network in tests.
