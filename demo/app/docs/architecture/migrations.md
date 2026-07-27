# Migrations

Migrations live in `migrations/` and are generated with Alembic.

- Never edit a migration that has been applied anywhere. Add a new one.
- Every migration needs a downgrade path.
- Index foreign keys.
- Schema changes are their own task packet, never a rider on a refactor.
