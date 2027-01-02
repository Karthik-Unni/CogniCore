# Windows development

Use PowerShell, Git, Python 3.13 and Node 24 for the current reproducible environment. Check `python --version` and select the correct interpreter explicitly if another version is first on PATH. A clean clone can use:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-phase2.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q
```

Do not replace an existing environment used for other work. The maintainer's prepared `.venv-phase2` remains usable by substituting that path. Virtual environments and `.data` are ignored; do not commit them or environment files.

```powershell
$env:COGNICORE_ADMIN_TOKEN = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
$env:COGNICORE_STORAGE_DIR = Join-Path $PWD '.data/local-worlds'
.\.venv\Scripts\python.exe -m uvicorn cognicore.backend.app:create_app --factory --host 127.0.0.1 --port 8000 --ws-max-size 4096 --limit-concurrency 64
```

Use a second terminal with the same token for the API example. Do not paste tokens into issues or PR evidence. If a sandbox blocks the Windows asyncio socket pair, run approved local tests with local socket permission rather than disabling tests. If pytest's temporary directory is unavailable, create `.data` and pass a dedicated `--basetemp .data/pytest-local` path; pytest may replace that test-owned directory.

For the **legacy local frontend only**, enter `demo/frontend`, run `npm ci`, `npm run build` and `npm run lint`. Do not deploy it. Lint does not cover its inline game script. The future showcase is a separate contributor milestone and its setup must be documented when merged.

See [testing](TESTING.md), [contribution policy](../../CONTRIBUTING.md) and [backend integration](../BACKEND_INTEGRATION.md).
