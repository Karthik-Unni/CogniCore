# Project Three.js skill provenance

- Source: https://github.com/CloudAI-X/threejs-skills
- Commit: `9dd1234d3a3bbc23be6d0d46bce63c2962b940c6`
- Installer: Codex bundled `skill-installer/scripts/install-skill-from-github.py`.
- Destination: repository `.agents/skills`, the supported project-level discovery location.
- License: MIT; notice retained at `.agents/skills/THREEJS-SKILLS-LICENSE.txt`.
- Installed 2026-12-31. Discoverable on the next turn.

Installed skills: `threejs-fundamentals`, `threejs-geometry`, `threejs-materials`, `threejs-lighting`, `threejs-textures`, `threejs-animation`, `threejs-loaders`, `threejs-shaders`, `threejs-postprocessing`, `threejs-interaction`, `threejs-performance`, `threejs-react-three-fiber`, `threejs-asset-pipeline`, `threejs-physics`.

Each installed directory contains only `SKILL.md`, with standard name/description frontmatter; no scripts or runtime dependencies were installed by these skills. Per-file hashes are recorded in `skills-inventory.json`. The source advertises Three.js r188, Fiber 9.8, Drei 10.7 and glTF Transform 4.5. These instructions are compatible with Codex's skill format, but their code examples are **not** drop-in fixes for the legacy r128 demo. Validate version-sensitive APIs against the selected implementation lockfile. In particular, the pmndrs `postprocessing` package currently excludes r188; native Three.js postprocessing and that package are different integration paths.

Game Studio remains the architecture/workflow guide. These project skills supplement its technical API guidance. No foreign installer, Claude-specific settings or global skill installation was used.
