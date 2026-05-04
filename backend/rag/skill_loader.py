import json
from pathlib import Path
from typing import Dict, Optional

from app.utils.logger import logger


class SkillLoader:
    """Load and parse department `skill.md` files.

    Supports three cases:
    - YAML frontmatter (---\nkey: value\n---\nbody)
    - JSON-like (file content is valid JSON)
    - Plain prompt (treat whole file as body)
    """

    def __init__(self, data_base_path: Optional[str] = None):
        if data_base_path is None:
            self.data_base_path = Path(__file__).parent.parent / "data"
        else:
            self.data_base_path = Path(data_base_path)

    def load_skill(self, department: str) -> Dict:
        department = department.lower()
        skill_path = self.data_base_path / department / "skill.md"
        if not skill_path.exists():
            logger.debug(f"No skill.md for {department}")
            return {}

        try:
            text = skill_path.read_text(encoding="utf-8")
            # remove BOM if present
            if text.startswith('\ufeff'):
                text = text.lstrip('\ufeff')

            # Case 1: YAML frontmatter
            if text.lstrip().startswith("---"):
                return self._parse_frontmatter(text)

            # Case 2: JSON-like
            stripped = text.lstrip()
            if stripped.startswith("{") or stripped.startswith("["):
                try:
                    payload = json.loads(text)
                    return {"meta": payload, "body": ""}
                except Exception:
                    # fallthrough to plain
                    logger.debug(f"skill.md for {department} looks like JSON but failed to parse; treating as plain text")

            # Case 3: plain
            return {"meta": {}, "body": text}

        except Exception as e:
            logger.error(f"Error reading skill.md for {department}: {e}")
            return {}

    def _parse_frontmatter(self, text: str) -> Dict:
        # Extract content between first two '---' markers
        parts = text.split("---")
        if len(parts) < 3:
            return {"meta": {}, "body": text}

        # parts[1] is frontmatter block, parts[2:] is the body
        fm = parts[1].strip().splitlines()
        meta = {}
        current_key = None
        for ln in fm:
            if not ln.strip():
                continue
            stripped = ln.lstrip()
            # list item (allow indentation)
            if stripped.startswith("-") and current_key:
                item = stripped.lstrip("- ")
                existing = meta.get(current_key)
                if existing is None:
                    meta[current_key] = [item]
                elif isinstance(existing, list):
                    existing.append(item)
                else:
                    # convert previous scalar to list
                    meta[current_key] = [existing, item]
                continue

            if ":" in ln:
                k, v = ln.split(":", 1)
                key = k.strip()
                val = v.strip()
                # try to parse JSON arrays/objects
                if val.startswith("[") or val.startswith("{"):
                    try:
                        val_parsed = json.loads(val)
                        meta[key] = val_parsed
                    except Exception:
                        meta[key] = val
                else:
                    # empty value -> prepare for possible list items
                    if val == "":
                        meta[key] = []
                    else:
                        meta[key] = val.strip('"')
                current_key = key
            else:
                # fallback: treat as continuation of previous key
                if current_key:
                    prev = meta.get(current_key, "")
                    meta[current_key] = f"{prev}\n{ln.strip()}"

        body = "".join(parts[2:]).lstrip('\n')
        return {"meta": meta, "body": body}


# singleton
_skill_loader = None


def get_skill_loader(data_base_path: Optional[str] = None) -> SkillLoader:
    global _skill_loader
    if _skill_loader is None:
        _skill_loader = SkillLoader(data_base_path=data_base_path)
    return _skill_loader
