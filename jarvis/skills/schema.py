"""Sottoinsieme di JSON Schema usato dagli strumenti: validazione degli schemi (all'avvio) e
degli argomenti (prima di eseguire). Niente dipendenze: gli schemi delle skill sono piatti."""

from __future__ import annotations

from typing import Any

from jarvis.core.grounding import KINDS, SOURCE_KEY

_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "array": (list,),
    "object": (dict,),
}
_PROPERTY_KEYS = {
    "type",
    "description",
    "enum",
    "items",
    "minimum",
    "maximum",
    "default",
    SOURCE_KEY,
}


def schema_errors(schema: dict[str, Any]) -> list[str]:
    """Errori di uno schema di parametri (vuoto = valido)."""
    if schema.get("type") != "object":
        return ['"type" deve essere "object"']
    props = schema.get("properties", {})
    if not isinstance(props, dict):
        return ['"properties" deve essere un oggetto']
    errors = []
    for name, prop in props.items():
        if not isinstance(prop, dict) or prop.get("type") not in _TYPES:
            errors.append(f"{name}: tipo mancante o non supportato")
            continue
        if unknown := set(prop) - _PROPERTY_KEYS:
            errors.append(f"{name}: chiavi non supportate {sorted(unknown)}")
        if SOURCE_KEY in prop and prop[SOURCE_KEY] not in KINDS:
            errors.append(f"{name}: {SOURCE_KEY} deve essere uno tra {list(KINDS)}")
        if "enum" in prop and not isinstance(prop["enum"], list):
            errors.append(f"{name}: enum deve essere una lista")
    required = schema.get("required", [])
    if not isinstance(required, list) or not set(required) <= set(props):
        errors.append('"required" deve elencare proprietà dichiarate')
    return errors


def args_errors(schema: dict[str, Any], args: dict[str, Any]) -> list[str]:
    """Errori degli argomenti di una chiamata, leggibili dal modello (FR-TOOL-004)."""
    props: dict[str, Any] = schema.get("properties", {})
    errors = [
        f"manca l'argomento obbligatorio '{n}'" for n in schema.get("required", []) if n not in args
    ]
    for name, value in args.items():
        prop = props.get(name)
        if prop is None:
            errors.append(f"argomento sconosciuto '{name}'")
            continue
        expected = _TYPES[prop["type"]]
        if not isinstance(value, expected) or (isinstance(value, bool) and bool not in expected):
            errors.append(f"'{name}' deve essere di tipo {prop['type']}")
        elif "enum" in prop and value not in prop["enum"]:
            errors.append(f"'{name}' deve essere uno tra {prop['enum']}")
        elif isinstance(value, int | float) and not isinstance(value, bool):
            if "minimum" in prop and value < prop["minimum"]:
                errors.append(f"'{name}' deve essere ≥ {prop['minimum']}")
            if "maximum" in prop and value > prop["maximum"]:
                errors.append(f"'{name}' deve essere ≤ {prop['maximum']}")
    return errors
