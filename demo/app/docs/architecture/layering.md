# Layering

shopcart is layered. Each layer may only call the one below it.

```
src/api/           HTTP handlers. Parse, validate, format responses.
src/services/      Business logic. Owns pricing, discounts, idempotency.
src/repositories/  Data access. Owns the shape of stored records.
src/worker/        Anything that must not block a request.
```

## Rules

- An API handler must not import from `src/repositories/`. It receives a
  repository instance as an argument so tests can pass a fake.
- A repository must not import from `src/services/`.
- Money arithmetic belongs in `src/services/`, not in a handler. A handler
  that computes a total inline cannot be unit tested without going through
  HTTP.

## Why the injection

`CartRepository` is constructed by the caller and passed in. Tests build one
with an in-memory dict; production builds one with a connection pool. No
module-level singletons.
