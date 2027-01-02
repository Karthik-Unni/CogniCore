# Linux development

Use Python 3.13 with venv support, Git and Node 24. Check interpreter versions before installing; distribution package names vary. In a clean clone:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-phase2.lock
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest -q
```

Start the local backend:

```bash
export COGNICORE_ADMIN_TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export COGNICORE_STORAGE_DIR="$PWD/.data/local-worlds"
.venv/bin/python -m uvicorn cognicore.backend.app:create_app --factory --host 127.0.0.1 --port 8000 --ws-max-size 4096 --limit-concurrency 64
```

Use the same token in a trusted second terminal for `examples/backend_demo.py seed` and `verify`. Never commit the token or storage directory. Do not run the development server as root or expose it to the public internet.

For legacy frontend verification, enter `demo/frontend`, then run `npm ci`, `npm run build` and `npm run lint`. This checks the preserved prototype and does not make it safe to deploy. The new showcase will have its own setup once the foundation issue merges.

Existing GitHub backend CI uses Ubuntu and Windows. This local assessment ran on Windows; inspect the actual CI jobs for target-platform evidence. See [testing](TESTING.md) and [backend integration](../BACKEND_INTEGRATION.md).
