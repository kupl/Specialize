"""CompCert evidence for guard-selected item assignment.

This frontend follows only the generic C branches reachable under an
extracted STORE_SUBSCR guard.  It currently recognizes two source profiles:

* dictionary assignment routes both sides to the same opaque owned-input leaf;
* exact-list/in-bounds compact-index assignment normalizes the distinct fast
  and generic bodies to the same ``items[index] = value`` observation.

``Py_NewRef`` and the generated close operations are normalized only at the
object-identity level.  Reference-count/finalizer behavior remains an explicit
semantic frontier in the proof plan.  CompCert checks two otherwise identical
wrappers around the opaque leaf, observing trace, temporaries, final memory,
and return outcome.  A separate generated-C receipt proves the common 3-to-0
success/error stack suffix.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_STORE_SUBSCR_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_STORE_SUBSCR_OBSERVATION_MODEL_ID,
    GUARD_SELECTED_STORE_SUBSCR_POSTLUDE_PROFILE,
    GuardSelectedStoreSubscrClightEvidence,
    CompCertBridgeError,
    CompCertToolchain,
    _ALLOWED_COMPCERT_AXIOMS,
    _configured_source_function_projection,
    _digest,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generated_tier1_ir import (
    GENERATED_STORE_SUBSCR_POSTLUDE_KIND,
    GeneratedTier1IRError,
    extract_generated_tier1_store_subscr_postlude,
    validate_generated_tier1_store_subscr_postlude,
)
from .generic_path_ir import GenericPathIR, _subscript_effect_index
from .ir import SpecializationRule, UopPart
from .source_effect_ir import SourceEffect, SourceEffectIndex, SourceEffectRegion
from .templates.evidence import (
    ConstructionEvidence,
    construction_evidence_is_coherent,
)


STORE_SUBSCR_SOURCE_VARIANT = "native-dict-owned-input-common-leaf"
STORE_SUBSCR_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.store-subscr.guard-selected-dict-slot+"
    "object-identity-refcount-quotient+same-owned-input-leaf.v1"
)
STORE_SUBSCR_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "owned-key-value-leaf+close-container+consume3+error-unwind"
)
STORE_SUBSCR_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "borrow-three+newref-key-value+owned-key-value-leaf+"
    "close-three+consume3+error-unwind"
)
STORE_SUBSCR_SELECTED_LEAF = "_PyDict_SetItem_Take2"

STORE_SUBSCR_LIST_SOURCE_VARIANT = (
    "exact-list-signed-compact-indexed-cell-store"
)
STORE_SUBSCR_LIST_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.store-subscr.guard-selected-exact-list+signed-compact-index+"
    "same-indexed-cell+object-identity-refcount-quotient.v1"
)
STORE_SUBSCR_LIST_FAST_POSTLUDE_SOURCE_PROTOCOL = (
    "steal-value+retain-list-index+close-index-container+consume3+"
    "success-only"
)
STORE_SUBSCR_LIST_GENERIC_POSTLUDE_SOURCE_PROTOCOL = (
    "borrow-three+exact-index-conversion+newref-value+close-three+"
    "consume3+error-unwind"
)
STORE_SUBSCR_LIST_OBSERVATION_KIND = "guard-selected-indexed-cell-store"
STORE_SUBSCR_DICT_OBSERVATION_KIND = "guard-selected-shared-owned-leaf"


@dataclass(frozen=True)
class _StoreSubscrProfile:
    evidence_variant: str
    source_variant: str
    source_observation_kind: str
    selected_leaf: str | None
    source_normalization_profile: str
    fast_postlude_source_protocol: str
    generic_postlude_source_protocol: str
    fast_cleanup_realization: str
    cleanup_member_count: int
    runtime_guard_count: int
    whole_transition: str
    semantic_boundary: str
    rocq_module_name: str


_DICT_PROFILE = _StoreSubscrProfile(
    evidence_variant="native-dict-store-slot-mutation",
    source_variant=STORE_SUBSCR_SOURCE_VARIANT,
    source_observation_kind=STORE_SUBSCR_DICT_OBSERVATION_KIND,
    selected_leaf=STORE_SUBSCR_SELECTED_LEAF,
    source_normalization_profile=STORE_SUBSCR_SOURCE_NORMALIZATION_PROFILE,
    fast_postlude_source_protocol=STORE_SUBSCR_FAST_POSTLUDE_SOURCE_PROTOCOL,
    generic_postlude_source_protocol=(
        STORE_SUBSCR_GENERIC_POSTLUDE_SOURCE_PROTOCOL
    ),
    fast_cleanup_realization="owned-two-plus-close-container",
    cleanup_member_count=1,
    runtime_guard_count=2,
    whole_transition=(
        "for the selected native dictionary assignment slot, the "
        "owned-input dictionary mutation has the same mutation and "
        "Python-exception outcomes as generic item assignment"
    ),
    semantic_boundary=(
        "compcert-opaque-dict-mutation-exception-consume3-output0-"
        "observation"
    ),
    rocq_module_name="StoreSubscrDictExtracted",
)

_LIST_PROFILE = _StoreSubscrProfile(
    evidence_variant="exact-list-compact-index-mutation",
    source_variant=STORE_SUBSCR_LIST_SOURCE_VARIANT,
    source_observation_kind=STORE_SUBSCR_LIST_OBSERVATION_KIND,
    selected_leaf=None,
    source_normalization_profile=(
        STORE_SUBSCR_LIST_SOURCE_NORMALIZATION_PROFILE
    ),
    fast_postlude_source_protocol=(
        STORE_SUBSCR_LIST_FAST_POSTLUDE_SOURCE_PROTOCOL
    ),
    generic_postlude_source_protocol=(
        STORE_SUBSCR_LIST_GENERIC_POSTLUDE_SOURCE_PROTOCOL
    ),
    fast_cleanup_realization="steal-value-plus-close-index-container",
    cleanup_member_count=2,
    runtime_guard_count=4,
    whole_transition=(
        "for an exact list and an in-bounds exact compact integer, the "
        "direct atomic slot replacement has the same alias-visible result "
        "as generic item assignment"
    ),
    semantic_boundary=(
        "compcert-exact-list-indexed-cell-mutation-consume3-output0-"
        "observation"
    ),
    rocq_module_name="StoreSubscrListIntExtracted",
)


def _unique_region(
    index: SourceEffectIndex,
    name: str,
    *,
    kinds: tuple[str, ...],
    source_file: str | None = None,
) -> SourceEffectRegion:
    matches = tuple(
        region
        for region in index.regions
        if region.provenance_name == name and region.region_kind in kinds
        and (source_file is None or region.span.source_file == source_file)
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            f"STORE_SUBSCR route has no unique {kinds} region {name}"
        )
    return matches[0]


def _branch_has(
    effect: SourceEffect, fragment: str, direction: str
) -> bool:
    return any(
        fragment in condition and actual_direction == direction
        for condition, actual_direction in zip(
            effect.branch_conditions,
            effect.branch_directions,
            strict=True,
        )
    )


def _call(
    region: SourceEffectRegion,
    subject: str,
    arguments: tuple[str, ...],
    *,
    required_branches: tuple[tuple[str, str], ...] = (),
) -> SourceEffect:
    matches = tuple(
        effect
        for effect in region.effects_of("call")
        if effect.subject == subject
        and tuple(effect.arguments) == arguments
        and all(
            _branch_has(effect, fragment, direction)
            for fragment, direction in required_branches
        )
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            f"STORE_SUBSCR route lost {region.provenance_name} -> "
            f"{subject}{arguments}"
        )
    return matches[0]


def _binding(
    role: str, symbol: str, region: SourceEffectRegion
) -> tuple[str, str, str, int, int, str]:
    return (
        role,
        symbol,
        region.span.source_file,
        region.span.start_line,
        region.span.end_line,
        region.source_hash,
    )


def _source_pattern_binding(
    root: Path,
    *,
    role: str,
    symbol: str,
    source_file: str,
    pattern: str,
) -> tuple[str, str, str, int, int, str]:
    source = (root / source_file).read_text()
    matches = tuple(re.finditer(pattern, source, re.MULTILINE | re.DOTALL))
    if len(matches) != 1:
        raise CompCertBridgeError(
            f"STORE_SUBSCR route has no unique source layout {symbol}"
        )
    match = matches[0]
    return (
        role,
        symbol,
        source_file,
        source.count("\n", 0, match.start()) + 1,
        source.count("\n", 0, match.end()) + 1,
        sha256(match.group(0).encode()).hexdigest(),
    )


def _has_effect(
    region: SourceEffectRegion,
    kind: str,
    subject: str,
    *,
    value_contains: str | None = None,
    arguments: tuple[str, ...] | None = None,
    branch: tuple[str, str] | None = None,
) -> bool:
    return any(
        effect.kind == kind
        and effect.subject == subject
        and (value_contains is None or value_contains in effect.value)
        and (arguments is None or tuple(effect.arguments) == arguments)
        and (
            branch is None
            or branch in tuple(zip(
                effect.branch_conditions,
                effect.branch_directions,
                strict=True,
            ))
        )
        for effect in region.effects
    )


def _store_subscr_profile(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> _StoreSubscrProfile | None:
    if (
        evidence is None
        or not construction_evidence_is_coherent(evidence, rule)
        or rule.family != "STORE_SUBSCR"
        or rule.deopt.target != "STORE_SUBSCR"
        or evidence.evidence_kind != "store-subscr-construction"
        or evidence.generic_operation != "alias-visible-item-assignment"
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or len(rule.fast_action.inputs) != 3
        or not rule.guards
    ):
        return None

    if (
        evidence.variant_id == _DICT_PROFILE.evidence_variant
        and len(rule.fast_action.outputs) == 1
        and re.search(
            r"\b" + re.escape(STORE_SUBSCR_SELECTED_LEAF) + r"\s*\(",
            rule.fast_action.body,
        ) is not None
        and "ERROR_IF" in rule.fast_action.body
        and len(rule.guards) == _DICT_PROFILE.runtime_guard_count
        and all(guard.stack_offsets == (1,) for guard in rule.guards)
        and any(
            "mp_ass_subscript" in guard.condition
            and "_PyDict_StoreSubscript" in guard.condition
            for guard in rule.guards
        )
        and tuple(
            (effect.primitive, effect.classification)
            for effect in rule.runtime_effects
        ) == (("ERROR_IF", "python_exception"),)
    ):
        return _DICT_PROFILE

    guards = rule.guards
    if (
        evidence.variant_id == _LIST_PROFILE.evidence_variant
        and len(rule.fast_action.outputs) == 2
        and len(guards) == _LIST_PROFILE.runtime_guard_count
        and tuple(guard.stack_offsets for guard in guards)
        == ((0,), (1,), (2, 1, 0), (2, 1, 0))
        and guards[0].predicate_semantic_id
        == "cpython.predicate.exact-compact-int.v1"
        and guards[1].predicate_semantic_id
        == "cpython.predicate.exact-list.v1"
        and guards[2].predicate == "LOCK_OBJECT"
        and "index < 0 || index >= len" in guards[3].condition
        and "_PyLong_CompactValue" in rule.fast_action.body
        and "FT_ATOMIC_STORE_PTR_RELEASE" in rule.fast_action.body
        and "_PyList_ITEMS" in rule.fast_action.body
        and "PyStackRef_AsPyObjectSteal" in rule.fast_action.body
        and "Py_DECREF ( old_value )" in rule.fast_action.body
        and not rule.runtime_effects
    ):
        return _LIST_PROFILE
    return None


def _runtime_guard_bindings(
    rule: SpecializationRule,
) -> tuple[tuple[str, tuple[int, ...], str, int, str], ...]:
    parts = {
        part.name: part for part in rule.parts if isinstance(part, UopPart)
    }
    bindings = tuple(
        (
            guard.uop,
            tuple(guard.stack_offsets),
            rule.source.file,
            parts[guard.uop].source_line,
            parts[guard.uop].body_sha256,
        )
        for guard in rule.guards
        if guard.uop in parts
    )
    if len(bindings) != len(rule.guards) or not bindings:
        raise CompCertBridgeError(
            "STORE_SUBSCR runtime guard source binding changed"
        )
    return bindings


def _macro_components(
    rule: SpecializationRule,
    profile: _StoreSubscrProfile,
) -> tuple[object, UopPart]:
    from .templates.macro_effect_ir import compose_macro_effect
    from .templates.normalize import normalize_rule

    result = compose_macro_effect(normalize_rule(rule))
    action_parts = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart) and part.name == rule.fast_action.uop
    )
    cleanup_parts = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart)
        and part.name != rule.fast_action.uop
        and part.stack.inputs
        and not part.stack.outputs
    )
    if (
        result.status != "ready"
        or result.effect is None
        or len(action_parts) != 1
        or len(cleanup_parts) != profile.cleanup_member_count
        or result.effect.input_extent.key() != (3, 0, 0)
        or result.effect.output_extent.key() != (0, 0, 0)
        or result.effect.realization_kind != "retained-action-then-cleanup"
        or result.effect.action_member_count != 1
        or result.effect.cleanup_member_count != profile.cleanup_member_count
    ):
        raise CompCertBridgeError(
            "STORE_SUBSCR macro lost its source-selected 3-to-0 postlude"
        )
    return result.effect, action_parts[0]


def supports_guard_selected_store_subscr(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> bool:
    """Recognize the capability from extracted shape, not opcode spelling."""

    profile = _store_subscr_profile(rule, evidence)
    if profile is None:
        return False
    try:
        _macro_components(rule, profile)
    except CompCertBridgeError:
        return False
    return True


def _extract_dict_source_route(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
) -> tuple[
    SourceEffectRegion,
    tuple[tuple[str, str, str, int, int, str], ...],
    tuple[tuple[str, bool], ...],
    str,
]:
    index = _subscript_effect_index(cpython_root)
    fast = _unique_region(
        index,
        rule.fast_action.uop,
        kinds=("op",),
        source_file=rule.source.file,
    )
    if (
        fast.span.source_file != rule.source.file
        or fast.span.start_line != rule.fast_action.source_line
    ):
        raise CompCertBridgeError("STORE_SUBSCR fast source region drifted")
    _call(
        fast,
        STORE_SUBSCR_SELECTED_LEAF,
        (
            "( PyDictObject * ) dict",
            "PyStackRef_AsPyObjectSteal ( sub )",
            "PyStackRef_AsPyObjectSteal ( value )",
        ),
    )

    generic_uop = _unique_region(
        index,
        "_STORE_SUBSCR",
        kinds=("op",),
        source_file="Python/bytecodes.c",
    )
    _call(
        generic_uop,
        "PyObject_SetItem",
        (
            "PyStackRef_AsPyObjectBorrow ( container )",
            "PyStackRef_AsPyObjectBorrow ( sub )",
            "PyStackRef_AsPyObjectBorrow ( v )",
        ),
    )
    generic_wrapper = _unique_region(
        index, "PyObject_SetItem", kinds=("function",)
    )
    _call(
        generic_wrapper,
        "m -> mp_ass_subscript",
        ("o", "key", "value"),
        required_branches=(
            ("o == NULL || key == NULL || value == NULL", "false"),
            ("m && m -> mp_ass_subscript", "true"),
        ),
    )
    slot = _unique_region(
        index, "_PyDict_StoreSubscript", kinds=("function",)
    )
    _call(
        slot,
        "PyDict_SetItem",
        ("mp", "v", "w"),
        required_branches=(("w == NULL", "false"),),
    )
    setitem = _unique_region(
        index, "PyDict_SetItem", kinds=("function",)
    )
    _call(
        setitem,
        STORE_SUBSCR_SELECTED_LEAF,
        (
            "( PyDictObject * ) op",
            "Py_NewRef ( key )",
            "Py_NewRef ( value )",
        ),
        required_branches=(("! PyDict_Check ( op )", "false"),),
    )
    newref = _unique_region(index, "_Py_NewRef", kinds=("function",))
    returns = tuple(newref.effects_of("return"))
    increfs = tuple(
        effect
        for effect in newref.effects_of("call")
        if effect.subject == "Py_INCREF"
        and tuple(effect.arguments) == ("obj",)
    )
    if (
        tuple(newref.parameters) != ("obj",)
        or len(returns) != 1
        or returns[0].subject != "obj"
        or len(increfs) != 1
    ):
        raise CompCertBridgeError(
            "Py_NewRef object-identity/refcount projection changed"
        )

    install_region = index.installing(rule.name)
    installs = tuple(
        effect
        for effect in install_region.effects_of("install")
        if effect.value == rule.name
    )
    if len(installs) != 1 or not installs[0].branch_conditions:
        raise CompCertBridgeError(
            "STORE_SUBSCR installation route is missing or ambiguous"
        )
    install = installs[0]
    installation_facts = tuple(
        (
            condition,
            (
                install.branch_directions[index]
                if index < len(install.branch_directions)
                else "true"
            )
            != "false",
        )
        for index, condition in enumerate(install.branch_conditions)
    )
    if (
        len(install.arguments) == 2
        and install.arguments[0]
        and install.arguments[1] in {"true", "false"}
    ):
        installation_facts += ((
            install.arguments[0], install.arguments[1] == "true"
        ),)
    installation_facts = tuple(dict.fromkeys(installation_facts))
    if not any(taken for _condition, taken in installation_facts):
        raise CompCertBridgeError(
            "STORE_SUBSCR installer has no selected branch"
        )
    bindings = (
        _binding("fast-action-entry", rule.fast_action.uop, fast),
        _binding(
            "fast-selected-leaf-route", STORE_SUBSCR_SELECTED_LEAF, fast
        ),
        _binding("generic-dispatch-uop", "_STORE_SUBSCR", generic_uop),
        _binding(
            "generic-mapping-dispatch", "PyObject_SetItem", generic_wrapper
        ),
        _binding(
            "generic-selected-slot", "_PyDict_StoreSubscript", slot
        ),
        _binding("generic-dict-setitem", "PyDict_SetItem", setitem),
        _binding("generic-newref-identity", "_Py_NewRef", newref),
        _binding(
            "generic-selected-leaf-route", STORE_SUBSCR_SELECTED_LEAF, setitem
        ),
    )
    installation_hash = _digest({
        "variant": construction_evidence.variant_id,
        "invariant": construction_evidence.installation_invariant,
        "locations": construction_evidence.installation_locations,
        "facts": installation_facts,
    })
    return fast, bindings, installation_facts, installation_hash


def _extract_list_source_route(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    toolchain: CompCertToolchain,
    output_dir: Path,
) -> tuple[
    SourceEffectRegion,
    tuple[tuple[str, str, str, int, int, str], ...],
    tuple[tuple[str, bool], ...],
    str,
]:
    """Bind only the exact-list/in-bounds generic assignment branch."""

    if (
        not generic_path.resolved
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation != "alias-visible-item-assignment"
        or generic_path.value_domain != "store-subscr-construction"
        or generic_path.input_arity != 3
        or generic_path.output_arity != 2
        or len(generic_path.semantic_frontier) != 2
        or generic_path.diagnostics != ("relational-c-evidence-required",)
    ):
        raise CompCertBridgeError(
            "list STORE_SUBSCR requires a two-frontier deferred generic path"
        )

    index = _subscript_effect_index(cpython_root)
    fast = _unique_region(
        index,
        rule.fast_action.uop,
        kinds=("op",),
        source_file=rule.source.file,
    )
    generic_uop = _unique_region(
        index, "_STORE_SUBSCR", kinds=("op",),
        source_file="Python/bytecodes.c",
    )
    wrapper = _unique_region(index, "PyObject_SetItem", kinds=("function",))
    list_type = _unique_region(index, "PyList_Type", kinds=("initializer",))
    list_mapping = _unique_region(
        index, "list_as_mapping", kinds=("initializer",)
    )
    outer_slot = _unique_region(
        index, "list_ass_subscript", kinds=("function",)
    )
    selected_slot = _unique_region(
        index, "list_ass_subscript_lock_held", kinds=("function",)
    )
    item_store = _unique_region(
        index, "list_ass_item_lock_held", kinds=("function",)
    )
    index_check = _unique_region(index, "_PyIndex_Check", kinds=("function",))
    number_index = _unique_region(index, "_PyNumber_Index", kinds=("function",))
    number_as_ssize = _unique_region(
        index, "PyNumber_AsSsize_t", kinds=("function",)
    )
    long_as_ssize = _unique_region(
        index, "PyLong_AsSsize_t", kinds=("function",)
    )
    long_type = _unique_region(index, "PyLong_Type", kinds=("initializer",))
    long_number = _unique_region(
        index, "long_as_number", kinds=("initializer",)
    )
    compact = _unique_region(index, "_PyLong_IsCompact", kinds=("function",))
    compact_value = _unique_region(
        index, "_PyLong_CompactValue", kinds=("function",)
    )
    newref = _unique_region(index, "_Py_NewRef", kinds=("function",))
    stackref_steal = _unique_region(
        index, "PyStackRef_AsPyObjectSteal", kinds=("function",)
    )

    if (
        fast.span.source_file != rule.source.file
        or fast.span.start_line != rule.fast_action.source_line
        or not _has_effect(
            fast, "call", "_PyLong_CompactValue",
            arguments=("( PyLongObject * ) sub",),
        )
        or not _has_effect(
            fast, "write", "index",
            value_contains="_PyLong_CompactValue",
        )
        or not _has_effect(
            fast, "write", "index", value_contains="+= len",
            branch=("index < 0", "true"),
        )
        or not _has_effect(
            fast, "call", "FT_ATOMIC_STORE_PTR_RELEASE",
            arguments=(
                "_PyList_ITEMS ( list ) [ index ]",
                "PyStackRef_AsPyObjectSteal ( value )",
            ),
        )
        or not _has_effect(
            fast, "call", "Py_DECREF", arguments=("old_value",),
        )
    ):
        raise CompCertBridgeError(
            "fast list STORE_SUBSCR no longer selects one normalized cell"
        )

    _call(
        generic_uop,
        "PyObject_SetItem",
        (
            "PyStackRef_AsPyObjectBorrow ( container )",
            "PyStackRef_AsPyObjectBorrow ( sub )",
            "PyStackRef_AsPyObjectBorrow ( v )",
        ),
    )
    _call(
        wrapper,
        "m -> mp_ass_subscript",
        ("o", "key", "value"),
        required_branches=(
            ("o == NULL || key == NULL || value == NULL", "false"),
            ("m && m -> mp_ass_subscript", "true"),
        ),
    )
    type_mapping = tuple(
        effect for effect in list_type.effects_of("bind")
        if effect.subject == "tp_as_mapping"
        and effect.value == "list_as_mapping"
    )
    mapping_slot = tuple(
        effect for effect in list_mapping.effects_of("bind")
        if effect.subject == "mp_ass_subscript"
        and effect.value == "list_ass_subscript"
    )
    long_type_number = tuple(
        effect for effect in long_type.effects_of("bind")
        if effect.subject == "tp_as_number"
        and effect.value == "long_as_number"
    )
    long_index_slot = tuple(
        effect for effect in long_number.effects_of("bind")
        if effect.subject == "nb_index"
        and effect.value not in {"", "0", "NULL"}
    )
    if not (
        len(type_mapping) == len(mapping_slot)
        == len(long_type_number) == len(long_index_slot) == 1
    ):
        raise CompCertBridgeError(
            "exact-list/exact-int tables no longer select the assignment route"
        )
    _call(
        outer_slot,
        "list_ass_subscript_lock_held",
        ("self", "item", "value"),
        required_branches=((
            "PySlice_Check ( item ) && value != NULL && "
            "PyList_CheckExact ( value )",
            "false",
        ),),
    )
    _call(
        selected_slot,
        "PyNumber_AsSsize_t",
        ("item", "PyExc_IndexError"),
        required_branches=(("_PyIndex_Check ( item )", "true"),),
    )
    _call(
        selected_slot,
        "list_ass_item_lock_held",
        ("self", "i", "value"),
        required_branches=(
            ("_PyIndex_Check ( item )", "true"),
            ("i == - 1 && PyErr_Occurred ( )", "false"),
        ),
    )
    if not (
        _has_effect(
            selected_slot, "write", "i",
            value_contains="+= PyList_GET_SIZE ( self )",
            branch=("i < 0", "true"),
        )
        and _has_effect(
            item_store, "call", "FT_ATOMIC_STORE_PTR_RELEASE",
            arguments=("a -> ob_item [ i ]", "Py_NewRef ( v )"),
            branch=("v == NULL", "false"),
        )
        and _has_effect(
            item_store, "call", "Py_DECREF", arguments=("tmp",),
            branch=("! valid_index ( i , Py_SIZE ( a ) )", "false"),
        )
        and _has_effect(
            item_store, "return", "0",
            branch=("! valid_index ( i , Py_SIZE ( a ) )", "false"),
        )
    ):
        raise CompCertBridgeError(
            "generic list assignment no longer stores the selected cell"
        )

    if not all((
        _has_effect(
            index_check, "return",
            "( tp_as_number != NULL && tp_as_number -> nb_index != NULL )",
        ),
        _has_effect(
            number_index, "return", "Py_NewRef ( item )",
            branch=("PyLong_Check ( item )", "true"),
        ),
        _has_effect(
            number_as_ssize, "call", "_PyNumber_Index",
            arguments=("item",),
        ),
        _has_effect(
            number_as_ssize, "call", "PyLong_AsSsize_t",
            arguments=("value",), branch=("value == NULL", "false"),
        ),
        _has_effect(
            long_as_ssize, "return", "_PyLong_CompactValue ( v )",
            branch=("_PyLong_IsCompact ( v )", "true"),
        ),
        _has_effect(
            compact, "return", "op -> long_value . lv_tag < "
            "( 2 << _PyLong_NON_SIZE_BITS )",
        ),
        _has_effect(
            compact_value, "return",
            "sign * ( Py_ssize_t ) op -> long_value . ob_digit [ 0 ]",
        ),
        tuple(newref.parameters) == ("obj",),
        _has_effect(newref, "return", "obj"),
        tuple(stackref_steal.parameters) == ("ref",),
        _has_effect(
            stackref_steal, "return", "BITS_TO_PTR ( ref )",
            branch=("PyStackRef_RefcountOnObject ( ref )", "true"),
        ),
        _has_effect(
            stackref_steal, "return",
            "Py_NewRef ( BITS_TO_PTR_MASKED ( ref ) )",
            branch=("PyStackRef_RefcountOnObject ( ref )", "false"),
        ),
    )):
        raise CompCertBridgeError(
            "compact-int or stackref object-identity projection changed"
        )

    configured_item, configured_body, configured_bindings = (
        _configured_source_function_projection(
            cpython_root,
            toolchain=toolchain,
            output_dir=output_dir / "configured-list-assignment",
            source_file="Objects/listobject.c",
            provider_symbol="list_ass_item_lock_held",
            candidates=(item_store,),
        )
    )
    compact_configured = re.sub(r"\s+", " ", configured_body)
    if (
        configured_item != item_store
        or "_Py_atomic_store" in configured_body
        or re.search(
            r"a\s*->\s*ob_item\s*\[\s*i\s*\]\s*=\s*"
            r"_Py_NewRef\s*\([^;]*v[^;]*\)\s*;",
            compact_configured,
        ) is None
    ):
        raise CompCertBridgeError(
            "configured list assignment is outside the sequential cell-store "
            "observation"
        )

    install_region = index.installing(rule.name)
    installs = tuple(
        effect for effect in install_region.effects_of("install")
        if effect.value == rule.name
    )
    if len(installs) != 1 or not installs[0].branch_conditions:
        raise CompCertBridgeError(
            "list STORE_SUBSCR installation route is missing or ambiguous"
        )
    install = installs[0]
    installation_facts = tuple(
        (
            condition,
            (
                install.branch_directions[position]
                if position < len(install.branch_directions)
                else "true"
            ) != "false",
        )
        for position, condition in enumerate(install.branch_conditions)
    )
    if (
        len(install.arguments) == 2
        and install.arguments[0]
        and install.arguments[1] in {"true", "false"}
    ):
        installation_facts += ((
            install.arguments[0], install.arguments[1] == "true"
        ),)
    installation_facts = tuple(dict.fromkeys(installation_facts))
    if not any(taken for _condition, taken in installation_facts):
        raise CompCertBridgeError(
            "list STORE_SUBSCR installer has no selected branch"
        )

    macro_bindings = (
        _source_pattern_binding(
            cpython_root,
            role="fast-list-items-layout",
            symbol="_PyList_ITEMS",
            source_file="Include/internal/pycore_list.h",
            pattern=(
                r"^#define\s+_PyList_ITEMS\s*\(op\)\s+"
                r"_Py_RVALUE\s*\(\s*_PyList_CAST\s*\(op\)\s*->\s*"
                r"ob_item\s*\)\s*$"
            ),
        ),
        _source_pattern_binding(
            cpython_root,
            role="fast-list-cell-reader-layout",
            symbol="PyList_GET_ITEM",
            source_file="Include/cpython/listobject.h",
            pattern=(
                r"^#define\s+PyList_GET_ITEM\s*\(op,\s*index\)\s+"
                r"\(_PyList_CAST\s*\(op\)\s*->\s*ob_item\s*"
                r"\[\(index\)\]\)\s*$"
            ),
        ),
        _source_pattern_binding(
            cpython_root,
            role="configured-gil-atomic-store-layout",
            symbol="FT_ATOMIC_STORE_PTR_RELEASE",
            source_file=(
                "Include/internal/pycore_pyatomic_ft_wrappers.h"
            ),
            pattern=(
                r"^#define\s+FT_ATOMIC_STORE_PTR_RELEASE\s*"
                r"\(value,\s*new_value\)\s+value\s*=\s*new_value\s*$"
            ),
        ),
    )
    bindings = (
        _binding("fast-action-entry", rule.fast_action.uop, fast),
        _binding("generic-dispatch-uop", "_STORE_SUBSCR", generic_uop),
        _binding("generic-mapping-dispatch", "PyObject_SetItem", wrapper),
        _binding("generic-exact-list-type", "PyList_Type", list_type),
        _binding("generic-list-mapping", "list_as_mapping", list_mapping),
        _binding("generic-list-slot", "list_ass_subscript", outer_slot),
        _binding(
            "generic-selected-index-branch",
            "list_ass_subscript_lock_held",
            selected_slot,
        ),
        _binding(
            "generic-selected-cell-store",
            "list_ass_item_lock_held",
            item_store,
        ),
        _binding("generic-index-check", "_PyIndex_Check", index_check),
        _binding("generic-number-index", "_PyNumber_Index", number_index),
        _binding(
            "generic-index-to-ssize", "PyNumber_AsSsize_t", number_as_ssize
        ),
        _binding(
            "generic-compact-ssize", "PyLong_AsSsize_t", long_as_ssize
        ),
        _binding("generic-exact-int-type", "PyLong_Type", long_type),
        _binding("generic-int-index-table", "long_as_number", long_number),
        _binding("compact-int-predicate", "_PyLong_IsCompact", compact),
        _binding(
            "shared-compact-index-projection",
            "_PyLong_CompactValue",
            compact_value,
        ),
        _binding("generic-newref-identity", "_Py_NewRef", newref),
        _binding(
            "fast-stackref-steal-identity",
            "PyStackRef_AsPyObjectSteal",
            stackref_steal,
        ),
        *macro_bindings,
        *configured_bindings,
    )
    installation_hash = _digest({
        "variant": construction_evidence.variant_id,
        "invariant": construction_evidence.installation_invariant,
        "locations": construction_evidence.installation_locations,
        "facts": installation_facts,
    })
    return fast, bindings, installation_facts, installation_hash


def render_store_subscr_slice(
    *,
    source_observation_kind: str = STORE_SUBSCR_DICT_OBSERVATION_KIND,
    leaf: str | None = STORE_SUBSCR_SELECTED_LEAF,
) -> str:
    if source_observation_kind == STORE_SUBSCR_LIST_OBSERVATION_KIND:
        if leaf is not None:
            raise CompCertBridgeError(
                "indexed-cell STORE_SUBSCR must not invent an opaque leaf"
            )
        return """struct _object;
typedef struct _object PyObject;

int _CRISFast(PyObject **items, long index, PyObject *value) {
    items[index] = value;
    return 0;
}

int _CRISGeneric(PyObject **items, long index, PyObject *value) {
    items[index] = value;
    return 0;
}
"""
    if (
        source_observation_kind != STORE_SUBSCR_DICT_OBSERVATION_KIND
        or leaf is None
        or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", leaf) is None
    ):
        raise CompCertBridgeError("STORE_SUBSCR leaf is not a C identifier")
    return f"""struct _object;
typedef struct _object PyObject;
struct _dictobject;
typedef struct _dictobject PyDictObject;

extern int {leaf}(PyDictObject *dict, PyObject *key, PyObject *value);

int _CRISFast(PyObject *dict, PyObject *key, PyObject *value) {{
    int err = {leaf}((PyDictObject *)dict, key, value);
    return err ? -1 : 0;
}}

int _CRISGeneric(PyObject *dict, PyObject *key, PyObject *value) {{
    int err = {leaf}((PyDictObject *)dict, key, value);
    return err ? -1 : 0;
}}
"""


def build_guard_selected_store_subscr_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedStoreSubscrClightEvidence:
    """Compile and kernel-check one guard-selected mutation quotient."""

    profile = _store_subscr_profile(rule, construction_evidence)
    if profile is None or not supports_guard_selected_store_subscr(
        rule, construction_evidence
    ):
        raise CompCertBridgeError(
            "rule has no source-derived item-store capability"
        )
    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    if profile is _DICT_PROFILE:
        route = _extract_dict_source_route(
            cpython_root=cpython_root,
            rule=rule,
            construction_evidence=construction_evidence,
        )
    else:
        route = _extract_list_source_route(
            cpython_root=cpython_root,
            rule=rule,
            construction_evidence=construction_evidence,
            generic_path=generic_path,
            toolchain=toolchain,
            output_dir=output_dir,
        )
    fast_region, bindings, installation_facts, installation_hash = route
    macro_effect, action_part = _macro_components(rule, profile)
    guard_bindings = _runtime_guard_bindings(rule)
    try:
        postlude = extract_generated_tier1_store_subscr_postlude(
            cpython_root=cpython_root,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=rule.fast_action.uop,
            generic_action_marker="_" + rule.deopt.target,
            consuming_leaf=profile.selected_leaf,
            canonical_profile=GUARD_SELECTED_STORE_SUBSCR_POSTLUDE_PROFILE,
            fast_cleanup_realization=profile.fast_cleanup_realization,
        )
    except GeneratedTier1IRError as exc:
        raise CompCertBridgeError(
            "generated STORE_SUBSCR Tier-1 postlude changed"
        ) from exc

    slice_text = render_store_subscr_slice(
        source_observation_kind=profile.source_observation_kind,
        leaf=profile.selected_leaf,
    )
    stem = "GuardSelectedStoreSubscrClight"
    generated_dir = output_dir / "generated"
    common_dir = output_dir / "common"
    generated_dir.mkdir(parents=True, exist_ok=True)
    common_dir.mkdir(parents=True, exist_ok=True)
    c_path = generated_dir / f"{stem}.c"
    c_path.write_text(slice_text)
    clightgen_axioms = _run(
        [str(toolchain.clightgen), "-normalize", c_path.name],
        cwd=generated_dir,
    )
    clight_path = generated_dir / f"{stem}.v"
    if not clight_path.is_file():
        raise CompCertBridgeError(
            "clightgen did not produce STORE_SUBSCR action AST"
        )

    common_source = (
        project_root
        / "tools/cpython_specialize/compcert/"
        "CompCertIdenticalActionObservation.v"
    )
    if not common_source.is_file():
        raise CompCertBridgeError(
            f"common identical-action proof is missing: {common_source}"
        )
    common_copy = common_dir / common_source.name
    shutil.copyfile(common_source, common_copy)
    certificate_path = generated_dir / f"{stem}Certificate.v"
    certificate_path.write_text(
        render_identical_action_certificate(generated_module=stem)
    )
    common_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            common_copy.name,
        ],
        cwd=common_dir,
    )
    generated_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(generated_dir), "ClightGenerated",
            clight_path.name,
        ],
        cwd=generated_dir,
    )
    certificate_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            "-Q", str(generated_dir), "ClightGenerated",
            certificate_path.name,
        ],
        cwd=generated_dir,
    )
    evidence = GuardSelectedStoreSubscrClightEvidence(
        schema_version=(
            GUARD_SELECTED_STORE_SUBSCR_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "clight-guard-selected-store-subscr-observation-kernel-checked"
        ),
        helper=None,
        operation="alias-visible-item-assignment",
        value_domain="store-subscr-construction",
        source_variant=profile.source_variant,
        source_observation_kind=profile.source_observation_kind,
        selected_leaf=profile.selected_leaf,
        rocq_module_name=profile.rocq_module_name,
        fast_entry_symbol=rule.fast_action.uop,
        generic_dispatch_symbol="_STORE_SUBSCR",
        generic_wrapper_symbol="PyObject_SetItem",
        source_normalization_profile=(
            profile.source_normalization_profile
        ),
        source_normalization_bindings=bindings,
        runtime_guard_source_bindings=guard_bindings,
        installation_source_facts=installation_facts,
        installation_semantic_sha256=installation_hash,
        fast_source_file=fast_region.span.source_file,
        fast_source_line=fast_region.span.start_line,
        fast_source_end_line=fast_region.span.end_line,
        fast_body_sha256=sha256(rule.fast_action.body.encode()).hexdigest(),
        fast_region_source_sha256=fast_region.source_hash,
        fast_macro_source_file=rule.source.file,
        fast_macro_source_line=action_part.source_line,
        fast_macro_body_sha256=action_part.body_sha256,
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        fast_postlude_source_protocol=(
            profile.fast_postlude_source_protocol
        ),
        generic_postlude_source_protocol=(
            profile.generic_postlude_source_protocol
        ),
        canonical_postlude_profile=(
            GUARD_SELECTED_STORE_SUBSCR_POSTLUDE_PROFILE
        ),
        generated_postlude_ir=postlude,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=(
            GUARD_SELECTED_STORE_SUBSCR_OBSERVATION_MODEL_ID
        ),
        compcert_version=toolchain.version,
        clightgen_executable_sha256=_sha256_file(toolchain.clightgen),
        combined_slice_sha256=sha256(slice_text.encode()).hexdigest(),
        clight_ast_sha256=_sha256_file(clight_path),
        rocq_common_proof_sha256=_sha256_file(common_copy),
        rocq_common_proof_module=common_copy.stem,
        rocq_certificate_sha256=_sha256_file(certificate_path),
        rocq_certificate_module=certificate_path.stem,
        rocq_fast_generic_identity_theorem=(
            "extracted_fast_generic_clight_identity"
        ),
        rocq_checked_pair="extracted_checked_identical_action_pair",
        rocq_globalenv="extracted_action_globalenv",
        rocq_fast_globalenv_theorem="extracted_fast_globalenv_binding",
        rocq_generic_globalenv_theorem=(
            "extracted_generic_globalenv_binding"
        ),
        rocq_relational_theorem="extracted_action_execution_agreement",
        rocq_axioms=tuple(sorted(
            set(clightgen_axioms)
            | set(common_axioms)
            | set(generated_axioms)
            | set(certificate_axioms)
        )),
        contract_derivation_ready=True,
    )
    evidence = replace(evidence, evidence_id=evidence.expected_evidence_id())
    validate_guard_selected_store_subscr_clight_evidence(evidence)
    return evidence


def _evidence_profile(
    evidence: GuardSelectedStoreSubscrClightEvidence,
) -> _StoreSubscrProfile:
    profiles = tuple(
        profile for profile in (_DICT_PROFILE, _LIST_PROFILE)
        if evidence.source_variant == profile.source_variant
        and evidence.source_observation_kind
        == profile.source_observation_kind
        and evidence.selected_leaf == profile.selected_leaf
        and evidence.rocq_module_name == profile.rocq_module_name
    )
    if len(profiles) != 1:
        raise CompCertBridgeError(
            "STORE_SUBSCR evidence does not select one source profile"
        )
    return profiles[0]


def validate_guard_selected_store_subscr_clight_evidence(
    evidence: GuardSelectedStoreSubscrClightEvidence,
) -> None:
    profile = _evidence_profile(evidence)
    try:
        validate_generated_tier1_store_subscr_postlude(
            evidence.generated_postlude_ir
        )
    except GeneratedTier1IRError as exc:
        raise CompCertBridgeError(
            "invalid generated STORE_SUBSCR postlude receipt"
        ) from exc
    sha256_pattern = re.compile(r"[0-9a-f]{64}")
    hashes = (
        evidence.fast_body_sha256,
        evidence.fast_region_source_sha256,
        evidence.installation_semantic_sha256,
        evidence.fast_macro_body_sha256,
        evidence.macro_effect_semantic_sha256,
        evidence.macro_effect_source_witness_sha256,
        evidence.generated_postlude_ir.semantic_sha256,
        evidence.generated_postlude_ir.source_witness_sha256,
        evidence.generic_path_semantic_sha256,
        evidence.generic_path_binding_sha256,
        evidence.clightgen_executable_sha256,
        evidence.combined_slice_sha256,
        evidence.clight_ast_sha256,
        evidence.rocq_common_proof_sha256,
        evidence.rocq_certificate_sha256,
    )
    roles = tuple(item[0] for item in evidence.source_normalization_bindings)
    role_symbols = {
        role: symbol
        for role, symbol, _source, _start, _end, _hash
        in evidence.source_normalization_bindings
    }
    if profile is _DICT_PROFILE:
        assert evidence.selected_leaf is not None
        required_roles = {
            "fast-action-entry": evidence.fast_entry_symbol,
            "fast-selected-leaf-route": evidence.selected_leaf,
            "generic-dispatch-uop": evidence.generic_dispatch_symbol,
            "generic-mapping-dispatch": evidence.generic_wrapper_symbol,
            "generic-selected-slot": "_PyDict_StoreSubscript",
            "generic-dict-setitem": "PyDict_SetItem",
            "generic-newref-identity": "_Py_NewRef",
            "generic-selected-leaf-route": evidence.selected_leaf,
        }
    else:
        required_roles = {
            "fast-action-entry": evidence.fast_entry_symbol,
            "generic-dispatch-uop": evidence.generic_dispatch_symbol,
            "generic-mapping-dispatch": evidence.generic_wrapper_symbol,
            "generic-exact-list-type": "PyList_Type",
            "generic-list-mapping": "list_as_mapping",
            "generic-list-slot": "list_ass_subscript",
            "generic-selected-index-branch": (
                "list_ass_subscript_lock_held"
            ),
            "generic-selected-cell-store": "list_ass_item_lock_held",
            "shared-compact-index-projection": "_PyLong_CompactValue",
            "generic-newref-identity": "_Py_NewRef",
            "fast-stackref-steal-identity": (
                "PyStackRef_AsPyObjectSteal"
            ),
            "configured-provider-projection": role_symbols.get(
                "configured-provider-projection", ""
            ),
        }
    expected_guard_offsets = (
        ((1,), (1,))
        if profile is _DICT_PROFILE
        else ((0,), (1,), (2, 1, 0), (2, 1, 0))
    )
    generated = evidence.generated_postlude_ir
    if (
        evidence.schema_version
        != GUARD_SELECTED_STORE_SUBSCR_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != "clight-guard-selected-store-subscr-observation-kernel-checked"
        or evidence.helper is not None
        or evidence.operation != "alias-visible-item-assignment"
        or evidence.value_domain != "store-subscr-construction"
        or evidence.source_variant != profile.source_variant
        or evidence.source_observation_kind
        != profile.source_observation_kind
        or evidence.selected_leaf != profile.selected_leaf
        or evidence.rocq_module_name != profile.rocq_module_name
        or evidence.source_normalization_profile
        != profile.source_normalization_profile
        or evidence.fast_source_file != "Python/bytecodes.c"
        or not (1 <= evidence.fast_source_line <= evidence.fast_source_end_line)
        or len(set(roles)) != len(roles)
        or any(
            role_symbols.get(role) != symbol
            for role, symbol in required_roles.items()
        )
        or (
            profile is _LIST_PROFILE
            and not role_symbols.get(
                "configured-provider-projection", ""
            ).startswith(
                "compcert-clightgen-E-configured-provider-v2;"
                "symbol=list_ass_item_lock_held;"
            )
        )
        or any(
            not source_file
            or start < 1
            or end < start
            or sha256_pattern.fullmatch(content_hash) is None
            for _role, _symbol, source_file, start, end, content_hash
            in evidence.source_normalization_bindings
        )
        or len(evidence.runtime_guard_source_bindings)
        != profile.runtime_guard_count
        or tuple(
            offsets for _uop, offsets, _file, _line, _hash
            in evidence.runtime_guard_source_bindings
        ) != expected_guard_offsets
        or any(
            source_file != "Python/bytecodes.c"
            or source_line < 1
            or sha256_pattern.fullmatch(content_hash) is None
            for _uop, offsets, source_file, source_line, content_hash
            in evidence.runtime_guard_source_bindings
        )
        or not any(taken for _condition, taken in evidence.installation_source_facts)
        or evidence.fast_postlude_source_protocol
        != profile.fast_postlude_source_protocol
        or evidence.generic_postlude_source_protocol
        != profile.generic_postlude_source_protocol
        or evidence.canonical_postlude_profile
        != GUARD_SELECTED_STORE_SUBSCR_POSTLUDE_PROFILE
        or evidence.observation_model_id
        != GUARD_SELECTED_STORE_SUBSCR_OBSERVATION_MODEL_ID
        or generated.canonical_kind != GENERATED_STORE_SUBSCR_POSTLUDE_KIND
        or generated.canonical_profile != evidence.canonical_postlude_profile
        or generated.fast.consuming_leaf != profile.selected_leaf
        or generated.fast.cleanup_realization
        != profile.fast_cleanup_realization
        or generated.fast.guard_deopt_count != profile.runtime_guard_count
        or evidence.rocq_common_proof_module
        != "CompCertIdenticalActionObservation"
        or evidence.rocq_fast_generic_identity_theorem
        != "extracted_fast_generic_clight_identity"
        or evidence.rocq_checked_pair
        != "extracted_checked_identical_action_pair"
        or evidence.rocq_globalenv != "extracted_action_globalenv"
        or evidence.rocq_fast_globalenv_theorem
        != "extracted_fast_globalenv_binding"
        or evidence.rocq_generic_globalenv_theorem
        != "extracted_generic_globalenv_binding"
        or evidence.rocq_relational_theorem
        != "extracted_action_execution_agreement"
        or any(sha256_pattern.fullmatch(item) is None for item in hashes)
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or not evidence.contract_derivation_ready
        or evidence.evidence_id != evidence.expected_evidence_id()
    ):
        raise CompCertBridgeError(
            "invalid or overstated guard-selected STORE_SUBSCR receipt"
        )


def validate_guard_selected_store_subscr_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedStoreSubscrClightEvidence,
) -> None:
    validate_guard_selected_store_subscr_clight_evidence(evidence)
    profile = _evidence_profile(evidence)
    macro_effect, action_part = _macro_components(rule, profile)
    derived_contract = (
        "compcert-guard-selected-store-subscr:" + evidence.evidence_id
    )
    action_shape_valid = (
        len(rule.fast_action.outputs) == 1
        and evidence.selected_leaf is not None
        and re.search(
            r"\b" + re.escape(evidence.selected_leaf) + r"\s*\(",
            rule.fast_action.body,
        ) is not None
        and tuple(
            (effect.primitive, effect.classification)
            for effect in rule.runtime_effects
        ) == (("ERROR_IF", "python_exception"),)
        if profile is _DICT_PROFILE
        else (
            len(rule.fast_action.outputs) == 2
            and "FT_ATOMIC_STORE_PTR_RELEASE" in rule.fast_action.body
            and "_PyList_ITEMS" in rule.fast_action.body
            and "_PyLong_CompactValue" in rule.fast_action.body
            and not rule.runtime_effects
        )
    )
    if (
        rule.family != "STORE_SUBSCR"
        or rule.deopt.target != "STORE_SUBSCR"
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or len(rule.fast_action.inputs) != 3
        or not action_shape_valid
        or rule.fast_action.source_line != evidence.fast_source_line
        or action_part.body_text != rule.fast_action.body
        or action_part.body_sha256 != evidence.fast_body_sha256
        or action_part.body_sha256 != evidence.fast_macro_body_sha256
        or _runtime_guard_bindings(rule)
        != evidence.runtime_guard_source_bindings
        or evidence.generated_postlude_ir.fast.target != rule.name
        or evidence.generated_postlude_ir.fast.action_marker
        != rule.fast_action.uop
        or evidence.generated_postlude_ir.generic.target != rule.deopt.target
        or macro_effect.semantic_sha256
        != evidence.macro_effect_semantic_sha256
        or macro_effect.source_witness_sha256
        != evidence.macro_effect_source_witness_sha256
        or rule.fast_action.trusted_contract
        not in {f"trusted:uop:{rule.fast_action.uop}", derived_contract}
    ):
        raise CompCertBridgeError(
            "STORE_SUBSCR Clight receipt does not bind the current RuleIR"
        )
