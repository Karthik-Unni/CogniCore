# CogniCore Showcase Shell (FE-01)

Isolated, typed React Three Fiber shell for CogniCore.

## Boundaries

- **Isolated** from the legacy `demo/frontend` prototype and Python backend packages.
- **Offline & self-contained**: zero backend calls, zero provider credentials, zero external fonts or assets.
- **No simulated intelligence**: Python remains authoritative for all character intelligence, memory, emotion, secrets, and actions.
- **Minimal scope**: renders one WebGL `<Canvas>` with an original geometric scene, accessible keyboard-navigable DOM overlay controls, loading/WebGL failure fallbacks, and clean unmount disposal.

## Dependencies

Exact pinned versions matching `docs/ARCHITECTURE.md`:

- `react` / `react-dom` `19.3.1` (MIT)
- `three` `0.188.0` (MIT)
- `@react-three/fiber` `9.8.2` (MIT)
- `@react-three/drei` `10.7.9` (MIT)
- `vite` `8.4.6` (MIT)

No physics engine, post-processing stack, or custom-licensed animation library is included in this shell.

## Commands

Run from `showcase/`:

```bash
npm ci
npm run typecheck
npm run lint
npm run build
npm run test:e2e
```

To run the Playwright smoke test against an installed system Chrome instead of Playwright's bundled Chromium:

```bash
PLAYWRIGHT_CHANNEL=chrome npm run test:e2e
```

On PowerShell:

```powershell
$env:PLAYWRIGHT_CHANNEL = "chrome"
npm run test:e2e
```
