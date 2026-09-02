"""CompCert evidence for guard-selected attribute loads.

The generic ``LOAD_ATTR`` implementation contains method lookup, descriptor
dispatch, instance dictionaries, inline values, slots, and error paths.  A
specialization reaches only one of those routes.  This frontend therefore
consumes the already extracted guard-selected ``GenericPathIR`` and normalizes
only its successful result/new-reference/owner-routing observation.  It never
parses or assigns a meaning to the complementary generic branches.

Two kinds of facts deliberately remain outside the generated Clight theorem:
descriptor/type-version adequacy and the profile-specific cache/layout
relation.  They stay visible as reviewed context frontiers.  The CompCert
receipt replaces only the handwritten claim that the complete fast and
generic transitions agree once those facts hold.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_LOAD_ATTR_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_LOAD_ATTR_OBSERVATION_MODEL_ID,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedLoadAttrClightEvidence,
    _ALLOWED_COMPCERT_AXIOMS,
    _digest,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generic_path_ir import (
    GenericPathIR,
    extract_load_attr_guard_directed_generic_path,
)
from .ir import SpecializationRule, UopPart
from .templates.evidence import (
    ConstructionEvidence,
    construction_evidence_is_coherent,
)


LOAD_ATTR_SOURCE_NORMALIZATION_PROFILE = (
    "cpython.load-attr.guard-selected-result+ownership+stack.v2"
)


@dataclass(frozen=True)
class _LoadAttrProfile:
    construction_kind: str
    evidence_variant: str
    source_profile: str
    generic_operation: str
    body_markers: tuple[str, ...]
    forbidden_body_markers: tuple[str, ...]
    expected_outputs: tuple[str, ...]
    guard_count: int
    macro_output_extent: tuple[int, int, int]
    macro_realization_kind: str
    cleanup_member_count: int
    owner_transition: str
    guard_scope: str
    result_normalization: str
    stack_observation: str
    rocq_module_name: str
    fast_action_kind: str = "uop"
    action_member_name: str | None = None
    action_member_count: int = 1
    rule_action_inputs: tuple[str, ...] = ("owner",)
    rule_action_outputs: tuple[str, ...] | None = None
    frontier_count: int = 2
    frontier_anchor: str = (
        "descriptor-classification+type-version-invalidation"
    )


_PROFILES = (
    _LoadAttrProfile(
        construction_kind="cache-version-attribute-lookup",
        evidence_variant="inline-values",
        source_profile="inline-instance-value",
        generic_operation="attribute-lookup-with-descriptor-user-code",
        body_markers=(
            "value_ptr",
            "FT_ATOMIC_LOAD_PTR_ACQUIRE",
            "PyStackRef_FromPyObjectNew",
        ),
        forbidden_body_markers=("DK_UNICODE_ENTRIES", "PyObject * * addr"),
        expected_outputs=("attr", "o"),
        guard_count=3,
        macro_output_extent=(1, 0, 1),
        macro_realization_kind="retained-action-cleanup-with-tail",
        cleanup_member_count=1,
        owner_transition="close-owner-after-selected-cell+conditional-null-tail",
        guard_scope="selected-ordinary-attribute-provider-only",
        result_normalization="same-selected-cell+nonnull+new-reference-event",
        stack_observation="one-input-one-result+oparg-low-bit-null-tail",
        rocq_module_name="LoadAttrInstanceValueExtracted",
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-attribute-lookup",
        evidence_variant="object-slot",
        source_profile="data-descriptor-slot",
        generic_operation="attribute-lookup-with-descriptor-user-code",
        body_markers=(
            "PyObject * * addr",
            "FT_ATOMIC_LOAD_PTR",
            "PyStackRef_FromPyObjectNew",
        ),
        forbidden_body_markers=("value_ptr", "DK_UNICODE_ENTRIES"),
        expected_outputs=("attr", "o"),
        guard_count=2,
        macro_output_extent=(1, 0, 1),
        macro_realization_kind="retained-action-cleanup-with-tail",
        cleanup_member_count=1,
        owner_transition="close-owner-after-selected-cell+conditional-null-tail",
        guard_scope="selected-ordinary-attribute-provider-only",
        result_normalization="same-selected-cell+nonnull+new-reference-event",
        stack_observation="one-input-one-result+oparg-low-bit-null-tail",
        rocq_module_name="LoadAttrSlotExtracted",
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-attribute-lookup",
        evidence_variant="materialized-dict-hint",
        source_profile="materialized-dict-value",
        generic_operation="attribute-lookup-with-descriptor-user-code",
        body_markers=(
            "_PyObject_GetManagedDict",
            "DK_UNICODE_ENTRIES",
            "PyStackRef_FromPyObjectNew",
        ),
        forbidden_body_markers=("value_ptr", "PyObject * * addr"),
        expected_outputs=("attr", "o"),
        guard_count=6,
        macro_output_extent=(1, 0, 1),
        macro_realization_kind="retained-action-cleanup-with-tail",
        cleanup_member_count=1,
        owner_transition="close-owner-after-selected-cell+conditional-null-tail",
        guard_scope="selected-ordinary-attribute-provider-only",
        result_normalization="same-selected-cell+nonnull+new-reference-event",
        stack_observation="one-input-one-result+oparg-low-bit-null-tail",
        rocq_module_name="LoadAttrWithHintExtracted",
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-attribute-lookup",
        evidence_variant="module-dict",
        source_profile="module-dict-value",
        generic_operation="attribute-lookup-with-descriptor-user-code",
        body_markers=(
            "PyModuleObject",
            "DK_UNICODE_ENTRIES",
            "PyStackRef_FromPyObjectNew",
        ),
        forbidden_body_markers=(
            "value_ptr",
            "PyObject * * addr",
            "_PyObject_GetManagedDict",
        ),
        expected_outputs=("attr", "o"),
        guard_count=3,
        macro_output_extent=(1, 0, 1),
        macro_realization_kind="retained-action-cleanup-with-tail",
        cleanup_member_count=1,
        owner_transition="close-owner-after-selected-cell+conditional-null-tail",
        guard_scope="selected-module-dictionary-provider-only",
        result_normalization="same-selected-cell+nonnull+new-reference-event",
        stack_observation="one-input-one-result+oparg-low-bit-null-tail",
        rocq_module_name="LoadAttrModuleExtracted",
        frontier_count=1,
        frontier_anchor=(
            "module-getattro+dict-keys-version-index-invalidation"
        ),
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-attribute-lookup",
        evidence_variant="module-dict-getattr-absence",
        source_profile="module-dict-value",
        generic_operation="attribute-lookup-with-descriptor-user-code",
        body_markers=(
            "PyModuleObject",
            "DK_UNICODE_ENTRIES",
            "PyStackRef_FromPyObjectNew",
        ),
        forbidden_body_markers=(
            "value_ptr",
            "PyObject * * addr",
            "_PyObject_GetManagedDict",
        ),
        expected_outputs=("attr", "o"),
        guard_count=3,
        macro_output_extent=(1, 0, 1),
        macro_realization_kind="retained-action-cleanup-with-tail",
        cleanup_member_count=1,
        owner_transition="close-owner-after-selected-cell+conditional-null-tail",
        guard_scope="selected-module-dictionary-provider-only",
        result_normalization="same-selected-cell+nonnull+new-reference-event",
        stack_observation="one-input-one-result+oparg-low-bit-null-tail",
        rocq_module_name="LoadAttrModuleExtracted",
        frontier_count=1,
        frontier_anchor=(
            "module-getattro+dict-keys-version-index-invalidation"
        ),
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-method-descriptor-routing",
        evidence_variant="method-with-values-type-version-only",
        source_profile="method-descriptor",
        generic_operation="attribute-lookup-with-descriptor-routing-effects",
        body_markers=(
            "descr != NULL",
            "Py_TPFLAGS_METHOD_DESCRIPTOR",
            "PyStackRef_FromPyObjectNew",
            "self = owner",
        ),
        forbidden_body_markers=("PyStackRef_CLOSE ( owner )",),
        expected_outputs=("attr", "self"),
        guard_count=2,
        macro_output_extent=(2, 0, 0),
        macro_realization_kind="consuming-action",
        cleanup_member_count=0,
        owner_transition="retain-owner-as-self",
        guard_scope="selected-method-descriptor-provider-only",
        result_normalization=(
            "same-selected-descriptor+nonnull+new-reference+retained-self"
        ),
        stack_observation="one-input-two-results",
        rocq_module_name="LoadAttrMethodWithValuesExtracted",
        frontier_count=3,
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-method-descriptor-routing",
        evidence_variant="nondescriptor-with-values-type-version-only",
        source_profile="nondata-descriptor",
        generic_operation="attribute-lookup-with-descriptor-routing-effects",
        body_markers=(
            "descr != NULL",
            "PyStackRef_CLOSE ( owner )",
            "PyStackRef_FromPyObjectNew",
        ),
        forbidden_body_markers=("self = owner", "Py_TPFLAGS_METHOD_DESCRIPTOR"),
        expected_outputs=("attr",),
        guard_count=2,
        macro_output_extent=(1, 0, 0),
        macro_realization_kind="consuming-action",
        cleanup_member_count=0,
        owner_transition="close-owner-without-self",
        guard_scope="selected-nondata-descriptor-provider-only",
        result_normalization=(
            "same-selected-descriptor+nonnull+new-reference+owner-consumed"
        ),
        stack_observation="one-input-one-result",
        rocq_module_name="LoadAttrNondescriptorWithValuesExtracted",
        frontier_count=3,
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-method-descriptor-routing",
        evidence_variant="method-no-dict",
        source_profile="method-descriptor",
        generic_operation="attribute-lookup-with-descriptor-routing-effects",
        body_markers=(
            "descr != NULL",
            "Py_TPFLAGS_METHOD_DESCRIPTOR",
            "PyStackRef_FromPyObjectNew",
            "self = owner",
            "tp_dictoffset == 0",
        ),
        forbidden_body_markers=("PyStackRef_CLOSE ( owner )",),
        expected_outputs=("attr", "self"),
        guard_count=1,
        macro_output_extent=(2, 0, 0),
        macro_realization_kind="consuming-action",
        cleanup_member_count=0,
        owner_transition="retain-owner-as-self",
        guard_scope="selected-method-descriptor-provider-only",
        result_normalization=(
            "same-selected-descriptor+nonnull+new-reference+retained-self"
        ),
        stack_observation="one-input-two-results",
        rocq_module_name="LoadAttrMethodNoDictExtracted",
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-method-descriptor-routing",
        evidence_variant="nondescriptor-no-dict",
        source_profile="nondata-descriptor",
        generic_operation="attribute-lookup-with-descriptor-routing-effects",
        body_markers=(
            "descr != NULL",
            "PyStackRef_CLOSE ( owner )",
            "PyStackRef_FromPyObjectNew",
            "tp_dictoffset == 0",
        ),
        forbidden_body_markers=("self = owner", "Py_TPFLAGS_METHOD_DESCRIPTOR"),
        expected_outputs=("attr",),
        guard_count=1,
        macro_output_extent=(1, 0, 0),
        macro_realization_kind="consuming-action",
        cleanup_member_count=0,
        owner_transition="close-owner-without-self",
        guard_scope="selected-nondata-descriptor-provider-only",
        result_normalization=(
            "same-selected-descriptor+nonnull+new-reference+owner-consumed"
        ),
        stack_observation="one-input-one-result",
        rocq_module_name="LoadAttrNondescriptorNoDictExtracted",
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-method-descriptor-routing",
        evidence_variant="method-lazy-dict",
        source_profile="method-descriptor",
        generic_operation="attribute-lookup-with-descriptor-routing-effects",
        body_markers=(
            "descr != NULL",
            "Py_TPFLAGS_METHOD_DESCRIPTOR",
            "PyStackRef_FromPyObjectNew",
            "self = owner",
        ),
        forbidden_body_markers=("PyStackRef_CLOSE ( owner )", "tp_dictoffset == 0"),
        expected_outputs=("attr", "self"),
        guard_count=2,
        macro_output_extent=(2, 0, 0),
        macro_realization_kind="consuming-action",
        cleanup_member_count=0,
        owner_transition="retain-owner-as-self",
        guard_scope="selected-method-descriptor-provider-only",
        result_normalization=(
            "same-selected-descriptor+nonnull+new-reference+retained-self"
        ),
        stack_observation="one-input-two-results",
        rocq_module_name="LoadAttrMethodLazyDictExtracted",
        frontier_count=3,
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-class-descriptor-routing",
        evidence_variant="immutable-metaclass",
        source_profile="class-dict-descriptor",
        generic_operation="class-attribute-lookup-with-metaclass-effects",
        body_markers=(
            "descr != NULL",
            "PyStackRef_FromPyObjectNew",
            "DECREF_INPUTS",
        ),
        forbidden_body_markers=(
            "value_ptr",
            "DK_UNICODE_ENTRIES",
            "PyObject * * addr",
        ),
        expected_outputs=("attr",),
        guard_count=2,
        macro_output_extent=(1, 0, 1),
        macro_realization_kind="direct-action-with-tail",
        cleanup_member_count=0,
        owner_transition=(
            "close-owner-after-cached-class-descriptor+conditional-null-tail"
        ),
        guard_scope="selected-class-dictionary-descriptor-provider-only",
        result_normalization=(
            "same-selected-class-descriptor+nonnull+new-reference-event"
        ),
        stack_observation="one-input-one-result+oparg-low-bit-null-tail",
        rocq_module_name="LoadAttrClassExtracted",
        action_member_name="_LOAD_ATTR_CLASS",
        frontier_count=3,
        frontier_anchor=(
            "metaclass-descriptor-classification+recursive-version-invalidation"
        ),
    ),
    _LoadAttrProfile(
        construction_kind="cache-version-class-descriptor-routing",
        evidence_variant="versioned-metaclass",
        source_profile="class-dict-descriptor",
        generic_operation="class-attribute-lookup-with-metaclass-effects",
        body_markers=(
            "descr != NULL",
            "PyStackRef_FromPyObjectNew",
            "DECREF_INPUTS",
        ),
        forbidden_body_markers=(
            "value_ptr",
            "DK_UNICODE_ENTRIES",
            "PyObject * * addr",
        ),
        expected_outputs=("attr",),
        guard_count=3,
        macro_output_extent=(1, 0, 1),
        macro_realization_kind="expanded-sequence",
        cleanup_member_count=0,
        owner_transition=(
            "close-owner-after-cached-class-descriptor+conditional-null-tail"
        ),
        guard_scope=(
            "selected-versioned-metaclass-class-dictionary-descriptor-provider-only"
        ),
        result_normalization=(
            "same-selected-class-descriptor+nonnull+new-reference-event"
        ),
        stack_observation="one-input-one-result+oparg-low-bit-null-tail",
        rocq_module_name="LoadAttrClassWithMetaclassCheckExtracted",
        fast_action_kind="macro",
        action_member_name="_LOAD_ATTR_CLASS",
        action_member_count=0,
        rule_action_inputs=("tos",),
        rule_action_outputs=("null",),
        frontier_count=3,
        frontier_anchor=(
            "metaclass-descriptor-classification+recursive-version-invalidation"
        ),
    ),
)


def _frontiers_match(
    profile: _LoadAttrProfile,
    contracts: tuple[str, ...],
) -> bool:
    """Check the reviewed context boundary selected by a source profile."""

    return (
        len(contracts) == profile.frontier_count
        and bool(contracts)
        and contracts[0] == profile.frontier_anchor
    )


def _action_member_name(
    rule: SpecializationRule,
    profile: _LoadAttrProfile,
) -> str:
    return profile.action_member_name or rule.fast_action.uop


def _action_member(
    rule: SpecializationRule,
    profile: _LoadAttrProfile,
) -> UopPart | None:
    matches = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart)
        and part.name == _action_member_name(rule, profile)
    )
    return matches[0] if len(matches) == 1 else None


def _rule_action_shape_matches(
    rule: SpecializationRule,
    profile: _LoadAttrProfile,
) -> bool:
    expected_outputs = (
        profile.rule_action_outputs
        if profile.rule_action_outputs is not None
        else profile.expected_outputs
    )
    return (
        rule.fast_action.kind == profile.fast_action_kind
        and rule.fast_action.inputs == profile.rule_action_inputs
        and rule.fast_action.outputs == expected_outputs
        and (
            profile.fast_action_kind != "macro"
            or rule.fast_action.uop.startswith("macro:")
        )
    )


def _profile(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> _LoadAttrProfile | None:
    if (
        evidence is None
        or not construction_evidence_is_coherent(evidence, rule)
        or rule.family != "LOAD_ATTR"
        or rule.deopt.target != "LOAD_ATTR"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.runtime_effects
    ):
        return None
    matches: list[_LoadAttrProfile] = []
    for profile in _PROFILES:
        action_member = _action_member(rule, profile)
        if (
            evidence.evidence_kind == profile.construction_kind
            and evidence.variant_id == profile.evidence_variant
            and evidence.generic_operation == profile.generic_operation
            and _frontiers_match(profile, evidence.remaining_contracts)
            and _rule_action_shape_matches(rule, profile)
            and len(rule.guards) == profile.guard_count
            and action_member is not None
            and all(
                marker in action_member.body_text
                for marker in profile.body_markers
            )
            and all(
                marker not in action_member.body_text
                for marker in profile.forbidden_body_markers
            )
        ):
            matches.append(profile)
    return matches[0] if len(matches) == 1 else None


def _macro_components(
    rule: SpecializationRule,
    profile: _LoadAttrProfile,
) -> tuple[object, UopPart]:
    from .templates.macro_effect_ir import compose_macro_effect
    from .templates.normalize import normalize_rule

    result = compose_macro_effect(normalize_rule(rule))
    action_parts = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart)
        and part.name == _action_member_name(rule, profile)
    )
    if (
        result.status != "ready"
        or result.effect is None
        or len(action_parts) != 1
        or result.effect.input_extent.key() != (1, 0, 0)
        or result.effect.output_extent.key() != profile.macro_output_extent
        or result.effect.realization_kind != profile.macro_realization_kind
        or result.effect.action_member_count != profile.action_member_count
        or result.effect.cleanup_member_count != profile.cleanup_member_count
    ):
        raise CompCertBridgeError(
            "LOAD_ATTR macro lost its source-profile result/ownership shape"
        )
    return result.effect, action_parts[0]


def supports_guard_selected_load_attr(
    rule: SpecializationRule,
    evidence: ConstructionEvidence | None,
) -> bool:
    """Recognize the capability from construction and action shape."""

    profile = _profile(rule, evidence)
    if profile is None:
        return False
    try:
        _macro_components(rule, profile)
    except CompCertBridgeError:
        return False
    return True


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
            "LOAD_ATTR runtime guard source binding changed"
        )
    return bindings


def _normalization_bindings(
    generic_path: GenericPathIR,
) -> tuple[tuple[str, str, str, int, int, str], ...]:
    generic_steps = tuple(
        step for step in generic_path.steps if step.kind == "generic-transition"
    )
    context_steps = tuple(
        step
        for step in generic_path.steps
        if step.kind == "specialization-context"
    )
    if not generic_steps or not context_steps:
        raise CompCertBridgeError(
            "LOAD_ATTR generic path lacks selected source/context statements"
        )
    return tuple(
        (
            f"{step.kind}-{index}",
            step.source_symbol,
            step.source_span.source_file,
            step.source_span.start_line,
            step.source_span.end_line,
            step.source_span.content_sha256,
        )
        for index, step in enumerate((*generic_steps, *context_steps), start=1)
    )


def _validate_generic_path(
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    cpython_root: Path,
    profile: _LoadAttrProfile,
) -> None:
    current = extract_load_attr_guard_directed_generic_path(
        rule, cpython_root, construction_evidence
    )
    if (
        generic_path != current
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation != profile.generic_operation
        or generic_path.value_domain != "load-attr-source-slice"
        or generic_path.input_arity != 1
        or generic_path.output_arity != len(profile.expected_outputs)
        or generic_path.diagnostics
        or len(generic_path.semantic_frontier) != 1
        or not generic_path.resolved
    ):
        raise CompCertBridgeError(
            "LOAD_ATTR requires the current guard-selected generic path"
        )


def render_load_attr_slice(profile: _LoadAttrProfile) -> str:
    """Render one source-shaped result/ownership C observation."""

    header = """struct _object;
typedef struct _object PyObject;

extern void _CRISObservedNewReference(PyObject *value);
"""
    if profile.owner_transition in {
        "close-owner-after-selected-cell+conditional-null-tail",
        "close-owner-after-cached-class-descriptor+conditional-null-tail",
    }:
        return header + """

PyObject *_CRISFast(PyObject **selected_cell) {
    PyObject *result = *selected_cell;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);
    return result;
}

PyObject *_CRISGeneric(PyObject **selected_cell) {
    PyObject *result = *selected_cell;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);
    return result;
}
"""
    if profile.owner_transition == "retain-owner-as-self":
        owner_event = "_CRISObservedRetainedSelf"
    elif profile.owner_transition == "close-owner-without-self":
        owner_event = None
    else:
        raise CompCertBridgeError(
            "LOAD_ATTR profile has no source-shaped owner observation"
        )
    owner_declaration = (
        f"extern void {owner_event}(PyObject *owner);\n"
        if owner_event is not None
        else ""
    )
    owner_observation = (
        f"    {owner_event}(owner);\n"
        if owner_event is not None
        else ""
    )
    return header + f"""
{owner_declaration}

PyObject *_CRISFast(PyObject **selected_descriptor, PyObject *owner) {{
    PyObject *result = *selected_descriptor;
    if (result == 0) {{
        return 0;
    }}
    _CRISObservedNewReference(result);
{owner_observation}
    return result;
}}

PyObject *_CRISGeneric(PyObject **selected_descriptor, PyObject *owner) {{
    PyObject *result = *selected_descriptor;
    if (result == 0) {{
        return 0;
    }}
    _CRISObservedNewReference(result);
{owner_observation}
    return result;
}}
"""


def build_guard_selected_load_attr_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedLoadAttrClightEvidence:
    """Compile and kernel-check one selected attribute-result observation."""

    profile = _profile(rule, construction_evidence)
    if profile is None or not supports_guard_selected_load_attr(
        rule, construction_evidence
    ):
        raise CompCertBridgeError(
            "rule has no source-derived LOAD_ATTR capability"
        )
    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    _validate_generic_path(
        rule, construction_evidence, generic_path, cpython_root, profile
    )
    macro_effect, action_part = _macro_components(rule, profile)
    bindings = _normalization_bindings(generic_path)
    guard_bindings = _runtime_guard_bindings(rule)
    installation_hash = _digest({
        "variant": construction_evidence.variant_id,
        "invariant": construction_evidence.installation_invariant,
        "producer_consumer": construction_evidence.producer_consumer_protocol,
        "stability": construction_evidence.stability_protocol,
        "locations": construction_evidence.installation_locations,
        "frontiers": construction_evidence.remaining_contracts,
    })

    slice_text = render_load_attr_slice(profile)
    stem = "GuardSelectedLoadAttrClight"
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
            "clightgen did not produce LOAD_ATTR observation AST"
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
    evidence = GuardSelectedLoadAttrClightEvidence(
        schema_version=(
            GUARD_SELECTED_LOAD_ATTR_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "clight-guard-selected-load-attr-observation-kernel-checked"
        ),
        helper=None,
        operation=profile.generic_operation,
        value_domain="load-attr-source-slice",
        construction_kind=profile.construction_kind,
        variant_id=profile.evidence_variant,
        source_profile=profile.source_profile,
        owner_transition=profile.owner_transition,
        guard_scope=profile.guard_scope,
        result_normalization=profile.result_normalization,
        stack_observation=profile.stack_observation,
        rocq_module_name=profile.rocq_module_name,
        fast_entry_symbol=action_part.name,
        generic_dispatch_symbol="_LOAD_ATTR",
        source_normalization_profile=LOAD_ATTR_SOURCE_NORMALIZATION_PROFILE,
        source_normalization_bindings=bindings,
        runtime_guard_source_bindings=guard_bindings,
        installation_provenance=construction_evidence.installation_locations,
        installation_semantic_sha256=installation_hash,
        fast_source_file=rule.source.file,
        fast_source_line=action_part.source_line,
        fast_source_end_line=action_part.source_line + max(
            0, action_part.body_text.count("\n")
        ),
        fast_body_sha256=action_part.body_sha256,
        fast_macro_source_file=rule.source.file,
        fast_macro_source_line=action_part.source_line,
        fast_macro_body_sha256=action_part.body_sha256,
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        macro_input_extent=macro_effect.input_extent.key(),
        macro_output_extent=macro_effect.output_extent.key(),
        retained_frontier_contracts=(
            construction_evidence.remaining_contracts
        ),
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=GUARD_SELECTED_LOAD_ATTR_OBSERVATION_MODEL_ID,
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
        rocq_generic_globalenv_theorem="extracted_generic_globalenv_binding",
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
    validate_guard_selected_load_attr_clight_evidence(evidence)
    return evidence


def _evidence_profile(
    evidence: GuardSelectedLoadAttrClightEvidence,
) -> _LoadAttrProfile:
    matches = tuple(
        profile
        for profile in _PROFILES
        if evidence.construction_kind == profile.construction_kind
        and evidence.variant_id == profile.evidence_variant
        and evidence.source_profile == profile.source_profile
        and evidence.operation == profile.generic_operation
        and evidence.owner_transition == profile.owner_transition
        and evidence.guard_scope == profile.guard_scope
        and evidence.result_normalization == profile.result_normalization
        and evidence.stack_observation == profile.stack_observation
        and evidence.rocq_module_name == profile.rocq_module_name
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            "LOAD_ATTR evidence does not select one source profile"
        )
    return matches[0]


def guard_selected_load_attr_generic_output_arity(
    evidence: GuardSelectedLoadAttrClightEvidence,
) -> int:
    """Return the selected generic action arity before the macro tail."""

    return len(_evidence_profile(evidence).expected_outputs)


def validate_guard_selected_load_attr_clight_evidence(
    evidence: GuardSelectedLoadAttrClightEvidence,
) -> None:
    profile = _evidence_profile(evidence)
    sha256_pattern = re.compile(r"[0-9a-f]{64}")
    hashes = (
        evidence.installation_semantic_sha256,
        evidence.fast_body_sha256,
        evidence.fast_macro_body_sha256,
        evidence.macro_effect_semantic_sha256,
        evidence.macro_effect_source_witness_sha256,
        evidence.generic_path_semantic_sha256,
        evidence.generic_path_binding_sha256,
        evidence.clightgen_executable_sha256,
        evidence.combined_slice_sha256,
        evidence.clight_ast_sha256,
        evidence.rocq_common_proof_sha256,
        evidence.rocq_certificate_sha256,
    )
    roles = tuple(item[0] for item in evidence.source_normalization_bindings)
    if (
        evidence.schema_version
        != GUARD_SELECTED_LOAD_ATTR_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != "clight-guard-selected-load-attr-observation-kernel-checked"
        or evidence.helper is not None
        or evidence.operation != profile.generic_operation
        or evidence.value_domain != "load-attr-source-slice"
        or evidence.construction_kind != profile.construction_kind
        or evidence.variant_id != profile.evidence_variant
        or evidence.source_profile != profile.source_profile
        or evidence.owner_transition != profile.owner_transition
        or evidence.guard_scope != profile.guard_scope
        or evidence.result_normalization != profile.result_normalization
        or evidence.stack_observation != profile.stack_observation
        or evidence.rocq_module_name != profile.rocq_module_name
        or (
            profile.action_member_name is not None
            and evidence.fast_entry_symbol != profile.action_member_name
        )
        or evidence.fast_entry_symbol == evidence.generic_dispatch_symbol
        or evidence.generic_dispatch_symbol != "_LOAD_ATTR"
        or evidence.source_normalization_profile
        != LOAD_ATTR_SOURCE_NORMALIZATION_PROFILE
        or not evidence.source_normalization_bindings
        or len(set(roles)) != len(roles)
        or not any(role.startswith("generic-transition-") for role in roles)
        or not any(
            role.startswith("specialization-context-") for role in roles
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
        != profile.guard_count
        or any(
            source_file != evidence.fast_source_file
            or source_line < 1
            or not offsets
            or sha256_pattern.fullmatch(content_hash) is None
            for _uop, offsets, source_file, source_line, content_hash
            in evidence.runtime_guard_source_bindings
        )
        or not evidence.installation_provenance
        or evidence.fast_source_file != "Python/bytecodes.c"
        or not (1 <= evidence.fast_source_line <= evidence.fast_source_end_line)
        or evidence.fast_macro_source_file != evidence.fast_source_file
        or evidence.fast_macro_source_line != evidence.fast_source_line
        or evidence.macro_input_extent != (1, 0, 0)
        or evidence.macro_output_extent != profile.macro_output_extent
        or not _frontiers_match(
            profile, evidence.retained_frontier_contracts
        )
        or evidence.observation_model_id
        != GUARD_SELECTED_LOAD_ATTR_OBSERVATION_MODEL_ID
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
            "invalid or overstated guard-selected LOAD_ATTR receipt"
        )


def validate_guard_selected_load_attr_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedLoadAttrClightEvidence,
) -> None:
    validate_guard_selected_load_attr_clight_evidence(evidence)
    profile = _evidence_profile(evidence)
    macro_effect, action_part = _macro_components(rule, profile)
    derived_contract = (
        "compcert-guard-selected-load-attr:" + evidence.evidence_id
    )
    original_contract = (
        f"trusted:macro:{rule.fast_action.uop.removeprefix('macro:')}"
        if rule.fast_action.kind == "macro"
        else f"trusted:uop:{rule.fast_action.uop}"
    )
    if (
        rule.family != "LOAD_ATTR"
        or rule.deopt.target != "LOAD_ATTR"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or not _rule_action_shape_matches(rule, profile)
        or len(rule.guards) != profile.guard_count
        or action_part.name != evidence.fast_entry_symbol
        or any(
            marker not in action_part.body_text
            for marker in profile.body_markers
        )
        or any(
            marker in action_part.body_text
            for marker in profile.forbidden_body_markers
        )
        or action_part.source_line != evidence.fast_source_line
        or (
            profile.fast_action_kind == "uop"
            and action_part.body_text != rule.fast_action.body
        )
        or action_part.body_sha256 != evidence.fast_body_sha256
        or action_part.body_sha256 != evidence.fast_macro_body_sha256
        or _runtime_guard_bindings(rule)
        != evidence.runtime_guard_source_bindings
        or macro_effect.semantic_sha256
        != evidence.macro_effect_semantic_sha256
        or macro_effect.source_witness_sha256
        != evidence.macro_effect_source_witness_sha256
        or macro_effect.input_extent.key() != evidence.macro_input_extent
        or macro_effect.output_extent.key() != evidence.macro_output_extent
        or rule.fast_action.trusted_contract
        not in {original_contract, derived_contract}
    ):
        raise CompCertBridgeError(
            "LOAD_ATTR Clight receipt does not bind the current RuleIR"
        )
