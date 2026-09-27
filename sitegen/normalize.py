"""Load the person and school alias rules (person_aliases.json,
school_aliases.json) and the stable-ID registry (data/entity_ids.json)."""

import json
from pathlib import Path
from types import SimpleNamespace


class AliasError(Exception):
    pass


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AliasError(f"cannot read {path}: {exc}") from exc


def load_aliases(person_path, school_path):
    """Return the rules with the attribute names the model uses."""
    person = _read(person_path)
    school = _read(school_path)
    splits = {}
    for entry in person.get("splits", []):
        key = (entry["name"], entry["contest"], int(entry["year"]))
        if key in splits:
            raise AliasError(f"{person_path}: duplicate split {key}")
        splits[key] = entry["slug"]
    return SimpleNamespace(
        NON_PERSON_NAMES=set(person.get("not_people", [])),
        NON_SCHOOL_VALUES=set(school.get("not_schools", [])),
        PERSON_ALIASES=dict(person.get("aliases", {})),
        PERSON_SPLITS=splits,
        SCHOOL_ALIASES=dict(school.get("aliases", {})),
        NOT_MERGED=[tuple(e["names"]) + (e.get("note", ""),) for e in person.get("not_merged", [])],
        KEPT_SEPARATE=[list(names) for names in school.get("kept_separate", [])],
    )


# ---------------------------------------------------------------------------
# Stable IDs: every canonical student gets a permanent P-number and every
# school an S-number. IDs are stored in data/entity_ids.json and are never
# reused: an entity that disappears keeps its record, marked "retired".
# ---------------------------------------------------------------------------

def _entity_key(kind, entity):
    if kind == "people":
        return f"{entity.key[0]}:{entity.key[1]}"
    return f"school:{entity.key}"


def assign_ids(path, model):
    """Give every person and school a stable ID. Returns (changed, notes)."""
    path = Path(path)
    registry = _read(path) if path.exists() else {"people": {}, "schools": {}}
    notes = []
    changed = False
    for kind, prefix, entities in (("people", "P", model.people), ("schools", "S", model.schools)):
        table = registry.setdefault(kind, {})
        by_key = {record["key"]: ident for ident, record in table.items()}
        used = set()
        next_number = max((int(ident[1:]) for ident in table), default=0) + 1
        ordered = sorted(entities, key=lambda e: (min(r.year for r in e.results), e.slug))
        for entity in ordered:
            key = _entity_key(kind, entity)
            ident = by_key.get(key)
            if ident is None:
                ident = f"{prefix}{next_number:05d}"
                next_number += 1
                table[ident] = {"key": key, "slug": entity.slug, "name": entity.name}
                changed = True
            record = table[ident]
            if record.get("slug") != entity.slug:
                notes.append((kind, ident, record.get("slug"), entity.slug))
                record.setdefault("previous_slugs", [])
                if record["slug"] not in record["previous_slugs"]:
                    record["previous_slugs"].append(record["slug"])
                record["slug"] = entity.slug
                changed = True
            if record.get("name") != entity.name:
                record["name"] = entity.name
                changed = True
            if record.pop("retired", None):
                changed = True
            entity.id = ident
            used.add(ident)
        for ident, record in table.items():
            if ident not in used and not record.get("retired"):
                record["retired"] = True
                changed = True
    if changed or not path.exists():
        ordered = {kind: dict(sorted(registry[kind].items())) for kind in ("people", "schools")}
        path.write_text(json.dumps(ordered, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return changed, notes


def previous_slugs(path):
    """[(kind, old_slug, ident)] for slugs that moved; used for 301 redirects."""
    path = Path(path)
    if not path.exists():
        return []
    registry = _read(path)
    out = []
    for kind in ("people", "schools"):
        for ident, record in registry.get(kind, {}).items():
            if record.get("retired"):
                continue
            for old in record.get("previous_slugs", []):
                out.append((kind, old, ident))
    return out
