"""Fail-closed source catalog for LOAD_ATTR cache-relation mutations.

The catalog is deliberately about the fields observed by the sequential
LOAD_ATTR cache protocols: type versions, dictionary-key versions,
name-to-index writes, split/inline value slots, and inline-layout validity.
Every write to those fields in the pinned sources must fall inside a
classified function body or report construction fails.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
from typing import Any

from .cache_construction import CacheConstructionError, _function_body, _render
from .extractor import analyze_cpython
from .templates.manifest import canonical_json, sha256_text
from .version_invalidation import _tokens


MUTATOR_CATALOG_SCHEMA_VERSION = 1


class LoadCacheMutatorError(RuntimeError):
    pass


# (file, function, protocol transition, required normalized source fragments)
_FUNCTION_SPECS = (
    (
        "Objects/typeobject.c",
        "set_version_unlocked",
        "central-type-version-write-callsite-classified",
        ("FT_ATOMIC_STORE_UINT_RELAXED ( tp -> tp_version_tag , version )",),
    ),
    (
        "Objects/typeobject.c",
        "type_modified_unlocked",
        "TypeVersionInvalidated+RecursiveSubclassVersionInvalidated",
        (
            "type_modified_unlocked ( subclass )",
            "set_version_unlocked ( type , 0 )",
        ),
    ),
    (
        "Objects/typeobject.c",
        "type_mro_modified",
        "TypeVersionInvalidated",
        ("set_version_unlocked ( type , 0 )",),
    ),
    (
        "Objects/typeobject.c",
        "fini_static_type",
        "profile-excluded-dead-type-finalization",
        ("set_version_unlocked ( type , 0 )",),
    ),
    (
        "Objects/dictobject.c",
        "new_keys_object",
        "new-table-construction-not-live-cache-mutation",
        (
            "dk -> dk_version = 0",
            "memset ( & dk -> dk_indices [ 0 ] , 0xff",
        ),
    ),
    (
        "Objects/dictobject.c",
        "new_dict_with_shared_keys",
        "new-value-array-construction-not-live-cache-mutation",
        ("values -> values [ i ] = NULL",),
    ),
    (
        "Objects/dictobject.c",
        "copy_values",
        "new-value-array-construction-not-live-cache-mutation",
        ("newvalues -> values [ i ] = values -> values [ i ]",),
    ),
    (
        "Objects/dictobject.c",
        "_PyObject_InitInlineValues",
        "new-inline-layout-construction-not-live-cache-mutation",
        (
            "values -> valid = 1",
            "values -> values [ i ] = NULL",
        ),
    ),
    (
        "Objects/dictobject.c",
        "_PyDictKeys_GetVersionForCurrentState",
        "keys-version-allocation-not-live-cache-mutation",
        (
            "FT_ATOMIC_STORE_UINT32_RELAXED ( dictkeys -> dk_version , dk_version )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "insert_combined_dict",
        "KeysVersionInvalidated",
        (
            "FT_ATOMIC_STORE_UINT32_RELAXED ( mp -> ma_keys -> dk_version , 0 )",
            "dictkeys_set_index ( mp -> ma_keys , hashpos , mp -> ma_keys -> dk_nentries )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "insert_split_key",
        "SharedKeysAppendRelationPreserved+KeysVersionInvalidated",
        (
            "FT_ATOMIC_STORE_UINT32_RELAXED ( keys -> dk_version , 0 )",
            "ix = keys -> dk_nentries",
            "dictkeys_set_index ( keys , hashpos , ix )",
            "split_keys_entry_added ( keys )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "_PyDict_InsertSplitValue",
        "ValueOnlyRelationPreserved",
        ("STORE_SPLIT_VALUE ( mp , ix",),
    ),
    (
        "Objects/dictobject.c",
        "insertdict",
        "ExactNameRelationRevalidated",
        (
            "insert_split_key ( mp -> ma_keys , key , hash )",
            "STORE_SPLIT_VALUE ( mp , ix , value )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "insert_to_emptydict",
        "new-table-construction-not-live-cache-mutation",
        ("dictkeys_set_index ( newkeys , hashpos , 0 )",),
    ),
    (
        "Objects/dictobject.c",
        "build_indices_generic",
        "new-table-construction-not-live-cache-mutation",
        ("dictkeys_set_index ( keys , i , ix )",),
    ),
    (
        "Objects/dictobject.c",
        "build_indices_unicode",
        "new-table-construction-not-live-cache-mutation",
        ("dictkeys_set_index ( keys , i , ix )",),
    ),
    (
        "Objects/dictobject.c",
        "delitem_common",
        "CachedSlotInvalidated-or-KeysVersionInvalidated",
        (
            "STORE_SPLIT_VALUE ( mp , ix , NULL )",
            "FT_ATOMIC_STORE_UINT32_RELAXED ( mp -> ma_keys -> dk_version , 0 )",
            "dictkeys_set_index ( mp -> ma_keys , hashpos , DKIX_DUMMY )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "clear_embedded_values",
        "CachedSlotInvalidated",
        ("FT_ATOMIC_STORE_PTR_RELEASE ( values -> values [ i ] , NULL )",),
    ),
    (
        "Objects/dictobject.c",
        "clear_lock_held",
        "CachedSlotInvalidated-or-container-replaced",
        (
            "clear_embedded_values ( oldvalues , oldkeys -> dk_nentries )",
            "FT_ATOMIC_STORE_PTR_RELEASE ( oldvalues -> values [ i ] , NULL )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "invalidate_and_clear_inline_values",
        "InlineLayoutInvalidated",
        (
            "FT_ATOMIC_STORE_UINT8 ( values -> valid , 0 )",
            "FT_ATOMIC_STORE_PTR_RELEASE ( values -> values [ i ] , NULL )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "dictresize",
        "InlineLayoutInvalidated-or-container-replaced",
        ("invalidate_and_clear_inline_values ( oldvalues )",),
    ),
    (
        "Objects/dictobject.c",
        "clear_inline_values",
        "InlineLayoutInvalidated",
        (
            "FT_ATOMIC_STORE_UINT8 ( values -> valid , 0 )",
            "Py_CLEAR ( values -> values [ i ] )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "set_dict_inline_values",
        "InlineLayoutInvalidated",
        ("clear_inline_values ( values )",),
    ),
    (
        "Objects/dictobject.c",
        "detach_dict_from_object",
        "InlineLayoutInvalidated",
        (
            "invalidate_and_clear_inline_values ( _PyObject_InlineValues ( obj ) )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "store_instance_attr_lock_held",
        "SharedKeysAppendRelationPreserved+ExactNameRelationRevalidated",
        (
            "insert_split_key ( keys , name , hash )",
            "FT_ATOMIC_STORE_PTR_RELEASE ( values -> values [ ix ] , Py_XNewRef ( value ) )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "dict_popitem_impl",
        "KeysVersionInvalidated",
        (
            "FT_ATOMIC_STORE_UINT32_RELAXED ( self -> ma_keys -> dk_version , 0 )",
            "dictkeys_set_index ( self -> ma_keys , j , DKIX_DUMMY )",
        ),
    ),
    (
        "Objects/dictobject.c",
        "_PyDict_ClearKeysVersionLockHeld",
        "KeysVersionInvalidated",
        ("FT_ATOMIC_STORE_UINT32_RELAXED ( mp -> ma_keys -> dk_version , 0 )",),
    ),
)


_WRITE_PATTERNS = {
    "type-version-clear-call": re.compile(
        r"set_version_unlocked\s*\(\s*type\s*,\s*0\s*\)"
    ),
    "type-version-field-write": re.compile(
        r"FT_ATOMIC_STORE_UINT_RELAXED\s*\(\s*tp->tp_version_tag\s*,"
    ),
    "keys-version-field-write": re.compile(
        r"(?m)^(?!\s*#).*?(?:dk->dk_version\s*=\s*0|"
        r"FT_ATOMIC_STORE_UINT32_RELAXED\s*\([^\n;]*dk_version[^\n;]*\))"
    ),
    "inline-layout-validity-write": re.compile(
        r"(?m)^(?!\s*#).*?(?:values->valid\s*=\s*1|"
        r"FT_ATOMIC_STORE_UINT8(?:_RELAXED)?\s*\([^\n;]*values->valid[^\n;]*\))"
    ),
    "value-location-write": re.compile(
        r"(?m)^(?!\s*#).*?(?:"
        r"STORE_SPLIT_VALUE\s*\(|"
        r"FT_ATOMIC_STORE_PTR_RELEASE\s*\(\s*[A-Za-z_]\w*->values\s*\[|"
        r"Py_CLEAR\s*\(\s*[A-Za-z_]\w*->values\s*\[|"
        r"[A-Za-z_]\w*->values\s*\[[^\n\]]+\]\s*=)"
    ),
    "name-to-index-write": re.compile(
        r"(?m)^(?!\s*#).*?(?:dictkeys_set_index\s*\([^;\n]*\);|"
        r"memset\s*\(\s*&dk->dk_indices\[0\])"
    ),
}


def _body_evidence(
    *, path: Path, relative: str, tokens: list[Any], function: str,
    transition: str, fragments: tuple[str, ...],
) -> dict[str, Any]:
    try:
        body = _function_body(tokens, function)
        normalized = _render(body)
        start_line = body[0].line
        end_line = body[-1].line
    except CacheConstructionError:
        normalized, start_line, end_line = _source_function_body(
            path.read_text(), function
        )
    compact = re.sub(r"\s+", "", normalized)
    missing = [fragment for fragment in fragments
               if re.sub(r"\s+", "", fragment) not in compact]
    if missing:
        raise LoadCacheMutatorError(
            f"{relative}:{function} lost transition fragments: {missing!r}"
        )
    return {
        "source_file": relative,
        "source_file_sha256": sha256(path.read_bytes()).hexdigest(),
        "function": function,
        "start_line": start_line,
        "end_line": end_line,
        "normalized_body_sha256": sha256_text(normalized),
        "transition": transition,
        "required_fragments": list(fragments),
    }


def _source_function_body(source: str, function: str) -> tuple[str, int, int]:
    """Fallback for definitions crossing mutually-exclusive preprocessor arms."""
    for match in re.finditer(rf"\b{re.escape(function)}\s*\(", source):
        open_paren = source.find("(", match.start())
        close_paren = _matching_source_delimiter(source, open_paren, "(", ")")
        cursor = close_paren + 1
        while cursor < len(source) and source[cursor].isspace():
            cursor += 1
        if cursor >= len(source) or source[cursor] != "{":
            continue
        close_brace = _matching_source_delimiter(source, cursor, "{", "}")
        return (
            source[cursor + 1 : close_brace],
            source.count("\n", 0, cursor) + 1,
            source.count("\n", 0, close_brace) + 1,
        )
    raise LoadCacheMutatorError(f"function definition not found: {function}")


def _matching_source_delimiter(
    source: str, start: int, opening: str, closing: str
) -> int:
    depth = 0
    quote: str | None = None
    line_comment = False
    block_comment = False
    escaped = False
    index = start
    while index < len(source):
        char = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if line_comment:
            if char == "\n":
                line_comment = False
            index += 1
            continue
        if block_comment:
            if char == "*" and following == "/":
                block_comment = False
                index += 2
            else:
                index += 1
            continue
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue
        if char == "/" and following == "/":
            line_comment = True
            index += 2
            continue
        if char == "/" and following == "*":
            block_comment = True
            index += 2
            continue
        if char in {'"', "'"}:
            quote = char
        elif char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return index
        index += 1

def _line_owner(
    relative: str, line: int, functions: list[dict[str, Any]]
) -> dict[str, Any] | None:
    matches = [
        item for item in functions
        if item["source_file"] == relative
        and item["start_line"] <= line <= item["end_line"]
    ]
    if len(matches) > 1:
        raise LoadCacheMutatorError(
            f"{relative}:{line} belongs to multiple classified functions"
        )
    return matches[0] if matches else None


def _write_coverage(
    cpython_root: Path, functions: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    sites: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    for relative in ("Objects/typeobject.c", "Objects/dictobject.c"):
        text = (cpython_root / relative).read_text()
        for field, pattern in _WRITE_PATTERNS.items():
            field_sites = []
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                owner = _line_owner(relative, line, functions)
                if owner is None:
                    raise LoadCacheMutatorError(
                        f"unclassified {field} write at {relative}:{line}"
                    )
                field_sites.append({
                    "field": field,
                    "source_file": relative,
                    "source_line": line,
                    "function": owner["function"],
                    "transition": owner["transition"],
                })
            sites.extend(field_sites)
            if field_sites:
                counts[field] = counts.get(field, 0) + len(field_sites)
    required = set(_WRITE_PATTERNS)
    if set(counts) != required or any(counts[key] == 0 for key in required):
        raise LoadCacheMutatorError(
            "mutation-field write coverage is incomplete: " + canonical_json(counts)
        )
    return sorted(
        sites, key=lambda item: (item["source_file"], item["source_line"], item["field"])
    ), dict(sorted(counts.items()))


def _call_sites(
    cpython_root: Path, function_records: list[dict[str, Any]],
    tokens_by_file: dict[str, list[Any]],
) -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {}
    for callee in (
        "set_version_unlocked",
        "type_modified_unlocked",
        "type_mro_modified",
        "insert_split_key",
        "invalidate_and_clear_inline_values",
        "clear_inline_values",
    ):
        sites: list[dict[str, Any]] = []
        for relative in ("Objects/typeobject.c", "Objects/dictobject.c"):
            tokens = tokens_by_file[relative]
            definition = next(
                (
                    item for item in function_records
                    if item["source_file"] == relative
                    and item["function"] == callee
                ),
                None,
            )
            for index, token in enumerate(tokens[:-1]):
                if token.text != callee or tokens[index + 1].text != "(":
                    continue
                line = token.line
                if definition is not None and line < definition["start_line"]:
                    # Function name/declaration precedes its first body token.
                    continue
                owner = _line_owner(relative, line, function_records)
                sites.append({
                    "source_file": relative,
                    "source_line": line,
                    "caller": None if owner is None else owner["function"],
                })
        if not sites:
            raise LoadCacheMutatorError(f"central transition {callee} has no callers")
        result[callee] = sites
    return result


def extract_load_attr_mutation_catalog(cpython_root: Path) -> dict[str, Any]:
    cpython_root = cpython_root.resolve()
    session = analyze_cpython(cpython_root)
    tokens_by_file: dict[str, list[Any]] = {}
    records: list[dict[str, Any]] = []
    for relative, function, transition, fragments in _FUNCTION_SPECS:
        if relative not in tokens_by_file:
            path = cpython_root / relative
            tokens_by_file[relative] = _tokens(path, session.analyzer.lexer)
        path = cpython_root / relative
        records.append(
            _body_evidence(
                path=path,
                relative=relative,
                tokens=tokens_by_file[relative],
                function=function,
                transition=transition,
                fragments=fragments,
            )
        )
    writes, write_counts = _write_coverage(cpython_root, records)
    catalog: dict[str, Any] = {
        "schema_version": MUTATOR_CATALOG_SCHEMA_VERSION,
        "source_version": session.cpython_version,
        "source_commit": session.commit,
        "profile": "gil-sequential-live-object-cache-protocol",
        "scope": {
            "observed_fields": sorted(_WRITE_PATTERNS),
            "free_threaded_memory_ordering": "excluded",
            "dead_type_finalization": "classified-profile-exclusion",
        },
        "functions": records,
        "central_transition_call_sites": _call_sites(
            cpython_root, records, tokens_by_file
        ),
        "classified_write_sites": writes,
        "classified_write_counts": write_counts,
        "relevant_mutator_coverage": {
            "status": "source-bound-certificate",
            "exhaustive": True,
            "criterion": (
                "every write to a runtime-observed type/key version, inline-layout "
                "validity, split-value slot, or name-to-index field is inside a "
                "classified function body"
            ),
        },
    }
    catalog["catalog_sha256"] = sha256_text(canonical_json(catalog))
    return catalog
