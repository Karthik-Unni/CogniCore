"""Collect local skill metadata and the tracked repository inventory."""
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
home = Path.home()
roots = [home / ".codex/skills", home / ".agents/skills", home / ".codex/plugins/cache", ROOT / ".agents/skills"]
skills = []
for root in roots:
    if not root.exists():
        continue
    for file in sorted(root.rglob("SKILL.md")):
        content = file.read_text(encoding="utf-8-sig")
        header = content.split("---", 2)[1] if content.startswith("---") else ""
        name = re.search(r"^name:\s*(.+)$", header, re.M)
        description = re.search(r"^description:\s*(.+)$", header, re.M)
        skills.append({
            "name": name.group(1).strip().strip('\"') if name else file.parent.name,
            "description": description.group(1).strip().strip('\"') if description else "",
            "path": str(file),
            "scope": "project" if root == ROOT / ".agents/skills" else "user-or-plugin-cache",
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        })
(OUT / "skills-inventory.json").write_text(json.dumps(skills, indent=2), encoding="utf-8")
files = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
inventory = [{"path": file, "bytes": (ROOT / file).stat().st_size,
              "lines": len((ROOT / file).read_text(encoding="utf-8").splitlines())} for file in files]
(OUT / "repository-inventory.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
commands = ["python", "py", "node", "npm", "git", "uv", "code", "gh", "docker", "blender", "ffmpeg", "magick", "gltf-transform", "gltfpack", "ktx", "toktx", "basisu", "tsc"]
(OUT / "command-inventory.json").write_text(json.dumps({c: shutil.which(c) for c in commands}, indent=2), encoding="utf-8")
print(json.dumps({"tracked_files": len(files), "skill_files_on_disk": len(skills), "project_skills": sum(s["scope"] == "project" for s in skills)}))
