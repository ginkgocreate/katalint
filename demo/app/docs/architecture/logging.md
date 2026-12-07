# Logging

- Use the shared structured logger. Never `print`.
- Every line carries the request id.
- Never log a token, password, card number, or a full request body.

| Level | Use |
| --- | --- |
| debug | local only |
| info | lifecycle events |
| warning | recovered from a problem |
| error | the request or job failed |
