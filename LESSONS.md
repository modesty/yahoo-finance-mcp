# Lessons

- After merging packaging metadata into a uv project, run `uv lock` and then `uv lock --check` before committing.
- Check Black's minimum version against the configured Python target in both dev dependency lists. Black 25.12.0 rejects `py315` even when the locked version passes.
- Test the Docker startup command with `PYTHONUNBUFFERED=1`. A startup banner on stdout can precede the first MCP response and break JSON parsing.
- A local `.venv` can make source-distribution builds fail on absolute interpreter symlinks; verify the wheel build separately and test sdist creation from a clean source tree.
- [yfinance 1.8.0 switched to GraphQL](https://github.com/ranaroussi/yfinance/pull/3018) after Yahoo retired `/xhr/ncp`. Story fields can be explicitly null. Use blank text for missing fields and fall back to `clickThroughUrl` when the canonical URL is unavailable.
