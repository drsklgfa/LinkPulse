# Contributing

1. Create a branch from `main`.
2. Install `requirements-dev.txt`.
3. Keep changes focused and add tests for behavior changes.
4. Run `python scripts/check_repository.py` and `pytest`.
5. Open a pull request using the template.

## Commit style

Use short imperative messages, for example:

```text
Add campaign analytics filters
Fix refresh token rotation
Document Redis fallback behavior
```

Never commit `.env`, database files, tokens or private URLs.
