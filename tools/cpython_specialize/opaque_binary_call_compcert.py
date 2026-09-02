"""Family-neutral CompCert bridge for guard-selected opaque binary calls.

The selected C leaf is deliberately left uninterpreted.  A family frontend
must content-bind two source routes -- the specialized action and only the
generic branch reachable under its guard -- to the same leaf.  This module
then compiles two identical normalized wrappers and proves equality of their
complete Clight statement observations.

The only opcode-specific datum consumed here is the result observation kind:

* ``pointer-null-retained`` observes a pointer result or NULL/error; and
* ``membership-int-retained`` observes negative/error versus canonical
  Boolean membership before separate cleanup; and
* ``membership-int-consuming`` observes the same normalized result when the
  action has already consumed both inputs before success or error transfer.

Neither kind assigns a Python denotation to the opaque leaf or inspects its
implementation body.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_OPAQUE_BINARY_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_OPAQUE_BINARY_CALL_OBSERVATION_MODEL_ID,
    GUARD_SELECTED_OPAQUE_BINARY_CALL_POSTLUDE_PROFILE,
    GUARD_SELECTED_OPAQUE_CONSUMING_MEMBERSHIP_CALL_OBSERVATION_MODEL_ID,
    GUARD_SELECTED_OPAQUE_CONSUMING_MEMBERSHIP_CALL_POSTLUDE_PROFILE,
    GUARD_SELECTED_OPAQUE_MEMBERSHIP_CALL_OBSERVATION_MODEL_ID,
    GUARD_SELECTED_OPAQUE_MEMBERSHIP_CALL_POSTLUDE_PROFILE,
    GuardSelectedOpaqueBinaryCallClightEvidence,
    CompCertBridgeError,
    CompCertToolchain,
    _ALLOWED_COMPCERT_AXIOMS,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generated_tier1_ir import (
    GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
    GENERATED_RETAINED_BINARY_POSTLUDE_KIND,
    GeneratedTier1IRError,
    extract_generated_tier1_binary_postlude,
    validate_generated_tier1_binary_postlude,
)
from .generic_path_ir import GenericPathIR
from .ir import SpecializationRule, UopPart


OPAQUE_BINARY_POINTER_NULL_OBSERVATION = "pointer-null-retained"
OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION = "membership-int-retained"
OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION = (
    "membership-int-consuming"
)

OPAQUE_BINARY_PYOBJECT_PAIR_ABI = "pyobject-pair"
OPAQUE_BINARY_PYSETOBJECT_FIRST_ABI = "pysetobject-first"

_OBSERVATION_PROFILES = {
    OPAQUE_BINARY_POINTER_NULL_OBSERVATION: (
        GUARD_SELECTED_OPAQUE_BINARY_CALL_OBSERVATION_MODEL_ID,
        GUARD_SELECTED_OPAQUE_BINARY_CALL_POSTLUDE_PROFILE,
    ),
    OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION: (
        GUARD_SELECTED_OPAQUE_MEMBERSHIP_CALL_OBSERVATION_MODEL_ID,
        GUARD_SELECTED_OPAQUE_MEMBERSHIP_CALL_POSTLUDE_PROFILE,
    ),
    OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION: (
        GUARD_SELECTED_OPAQUE_CONSUMING_MEMBERSHIP_CALL_OBSERVATION_MODEL_ID,
        GUARD_SELECTED_OPAQUE_CONSUMING_MEMBERSHIP_CALL_POSTLUDE_PROFILE,
    ),
}


@dataclass(frozen=True)
class GuardSelectedOpaqueBinaryCallRoute:
    """Source-derived input to the family-neutral Clight bridge."""

    operation: str
    value_domain: str
    source_variant: str
    selected_leaf: str
    fast_entry_symbol: str
    result_observation_kind: str
    call_abi_profile: str
    fast_source_file: str
    fast_source_line: int
    fast_source_end_line: int
    fast_region_source_sha256: str
    generic_dispatch_symbol: str
    generic_wrapper_symbol: str
    source_normalization_profile: str
    source_normalization_bindings: tuple[
        tuple[str, str, str, int, int, str], ...
    ]
    installation_source_facts: tuple[tuple[str, bool], ...]
    installation_semantic_sha256: str
    fast_postlude_source_protocol: str
    generic_postlude_source_protocol: str


def render_opaque_binary_call_slice(
    *,
    leaf: str,
    result_observation_kind: str,
    call_abi_profile: str,
) -> str:
    """Render the minimal normalized C quotient checked by CompCert."""

    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", leaf) is None:
        raise CompCertBridgeError("opaque binary leaf is not a C identifier")
    if call_abi_profile == OPAQUE_BINARY_PYOBJECT_PAIR_ABI:
        declaration_argument = "PyObject *container"
        call_argument = "container"
        extra_type = ""
    elif call_abi_profile == OPAQUE_BINARY_PYSETOBJECT_FIRST_ABI:
        declaration_argument = "PySetObject *container"
        call_argument = "(PySetObject *)container"
        extra_type = (
            "struct _setobject;\n"
            "typedef struct _setobject PySetObject;\n"
        )
    else:
        raise CompCertBridgeError("unknown opaque binary call ABI profile")

    if result_observation_kind == OPAQUE_BINARY_POINTER_NULL_OBSERVATION:
        if call_abi_profile != OPAQUE_BINARY_PYOBJECT_PAIR_ABI:
            raise CompCertBridgeError(
                "pointer/NULL observation requires a PyObject pair ABI"
            )
        return f"""struct _object;
typedef struct _object PyObject;

extern PyObject *{leaf}(PyObject *container, PyObject *key);

PyObject *_CRISFast(PyObject *container, PyObject *key) {{
    return {leaf}(container, key);
}}

PyObject *_CRISGeneric(PyObject *container, PyObject *key) {{
    return {leaf}(container, key);
}}
"""

    if result_observation_kind not in {
        OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION,
        OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION,
    }:
        raise CompCertBridgeError("unknown opaque binary result observation")
    return f"""struct _object;
typedef struct _object PyObject;
{extra_type}
extern int {leaf}({declaration_argument}, PyObject *key);

int _CRISFast(PyObject *container, PyObject *key, int oparg) {{
    int res = {leaf}({call_argument}, key);
    if (res < 0) {{
        return -1;
    }}
    return (res ^ oparg) ? 1 : 0;
}}

int _CRISGeneric(PyObject *container, PyObject *key, int oparg) {{
    int res = {leaf}({call_argument}, key);
    if (res < 0) {{
        return -1;
    }}
    return (res ^ oparg) ? 1 : 0;
}}
"""


def _macro_components(
    rule: SpecializationRule,
    result_observation_kind: str,
) -> tuple[object, UopPart]:
    from .templates.macro_effect_ir import compose_macro_effect
    from .templates.normalize import normalize_rule

    macro_result = compose_macro_effect(normalize_rule(rule))
    macro_effect = macro_result.effect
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
    if result_observation_kind in {
        OPAQUE_BINARY_POINTER_NULL_OBSERVATION,
        OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION,
    }:
        expected_outputs = 3
        expected_cleanup_count = 2
        expected_realization = "retained-action-then-cleanup"
    elif (
        result_observation_kind
        == OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION
    ):
        expected_outputs = 1
        expected_cleanup_count = 0
        expected_realization = "consuming-action"
    else:
        raise CompCertBridgeError(
            "opaque binary macro has an unknown observation kind"
        )
    if (
        macro_result.status != "ready"
        or macro_effect is None
        or len(action_parts) != 1
        or len(rule.fast_action.outputs) != expected_outputs
        or len(cleanup_parts) != expected_cleanup_count
        or macro_effect.input_extent.key() != (2, 0, 0)
        or macro_effect.output_extent.key() != (1, 0, 0)
        or macro_effect.realization_kind != expected_realization
        or macro_effect.action_member_count != 1
        or macro_effect.cleanup_member_count != expected_cleanup_count
    ):
        raise CompCertBridgeError(
            "opaque binary macro lost its source-selected 2-to-1 postlude"
        )
    return macro_effect, action_parts[0]


def _runtime_guard_bindings(
    rule: SpecializationRule,
) -> tuple[tuple[str, int, str, int, str], ...]:
    part_by_name = {
        part.name: part for part in rule.parts if isinstance(part, UopPart)
    }
    bindings = tuple(
        (
            guard.uop,
            guard.stack_offsets[0],
            rule.source.file,
            part_by_name[guard.uop].source_line,
            part_by_name[guard.uop].body_sha256,
        )
        for guard in rule.guards
        if len(guard.stack_offsets) == 1 and guard.uop in part_by_name
    )
    if not bindings or len(bindings) != len(rule.guards):
        raise CompCertBridgeError(
            "opaque binary runtime guard source binding changed"
        )
    return bindings


def build_guard_selected_opaque_binary_call_from_route(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    generic_path: GenericPathIR,
    route: GuardSelectedOpaqueBinaryCallRoute,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedOpaqueBinaryCallClightEvidence:
    """Compile and kernel-check one source-routed opaque binary call."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    profile = _OBSERVATION_PROFILES.get(route.result_observation_kind)
    if profile is None:
        raise CompCertBridgeError("opaque binary route has no observation")
    observation_model_id, canonical_postlude_profile = profile
    macro_effect, action_part = _macro_components(
        rule, route.result_observation_kind
    )
    runtime_guard_bindings = _runtime_guard_bindings(rule)

    try:
        canonical_kind = (
            GENERATED_CONSUMING_BINARY_POSTLUDE_KIND
            if route.result_observation_kind
            == OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION
            else GENERATED_RETAINED_BINARY_POSTLUDE_KIND
        )
        generated_postlude_ir = extract_generated_tier1_binary_postlude(
            cpython_root=cpython_root,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=rule.fast_action.uop,
            generic_action_marker="_" + rule.deopt.target,
            canonical_kind=canonical_kind,
            canonical_profile=canonical_postlude_profile,
        )
    except GeneratedTier1IRError as exc:
        raise CompCertBridgeError(
            "generated opaque-binary Tier-1 postlude changed"
        ) from exc

    slice_text = render_opaque_binary_call_slice(
        leaf=route.selected_leaf,
        result_observation_kind=route.result_observation_kind,
        call_abi_profile=route.call_abi_profile,
    )
    stem = "GuardSelectedOpaqueBinaryCallClight"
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
            "clightgen did not produce opaque-binary action AST"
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

    evidence = GuardSelectedOpaqueBinaryCallClightEvidence(
        schema_version=(
            GUARD_SELECTED_OPAQUE_BINARY_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "clight-guard-selected-opaque-binary-call-observation-"
            "kernel-checked"
        ),
        helper=None,
        operation=route.operation,
        value_domain=route.value_domain,
        source_variant=route.source_variant,
        selected_leaf=route.selected_leaf,
        fast_entry_symbol=route.fast_entry_symbol,
        result_observation_kind=route.result_observation_kind,
        call_abi_profile=route.call_abi_profile,
        fast_source_file=route.fast_source_file,
        fast_source_line=route.fast_source_line,
        fast_source_end_line=route.fast_source_end_line,
        fast_body_sha256=sha256(rule.fast_action.body.encode()).hexdigest(),
        fast_region_source_sha256=route.fast_region_source_sha256,
        generic_dispatch_symbol=route.generic_dispatch_symbol,
        generic_wrapper_symbol=route.generic_wrapper_symbol,
        source_normalization_profile=route.source_normalization_profile,
        source_normalization_bindings=route.source_normalization_bindings,
        runtime_guard_source_bindings=runtime_guard_bindings,
        installation_source_facts=route.installation_source_facts,
        installation_semantic_sha256=(
            route.installation_semantic_sha256
        ),
        fast_macro_source_file=rule.source.file,
        fast_macro_source_line=action_part.source_line,
        fast_macro_body_sha256=action_part.body_sha256,
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        fast_postlude_source_protocol=(
            route.fast_postlude_source_protocol
        ),
        generic_postlude_source_protocol=(
            route.generic_postlude_source_protocol
        ),
        canonical_postlude_profile=canonical_postlude_profile,
        generated_postlude_ir=generated_postlude_ir,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=observation_model_id,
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
    validate_guard_selected_opaque_binary_call_clight_evidence(evidence)
    return evidence


def validate_guard_selected_opaque_binary_call_clight_evidence(
    evidence: GuardSelectedOpaqueBinaryCallClightEvidence,
) -> None:
    """Validate a family-neutral source-route and its checked C receipt."""

    try:
        validate_generated_tier1_binary_postlude(
            evidence.generated_postlude_ir
        )
    except GeneratedTier1IRError as exc:
        raise CompCertBridgeError(
            "invalid generated opaque-binary Tier-1 postlude receipt"
        ) from exc

    expected_profile = _OBSERVATION_PROFILES.get(
        evidence.result_observation_kind
    )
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
    required_roles = {
        "fast-action-entry",
        "fast-selected-leaf-route",
        "generic-dispatch-uop",
        "generic-selected-leaf-route",
    }
    generated = evidence.generated_postlude_ir
    consuming_membership = (
        evidence.result_observation_kind
        == OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION
    )
    expected_generated_kind = (
        GENERATED_CONSUMING_BINARY_POSTLUDE_KIND
        if consuming_membership
        else GENERATED_RETAINED_BINARY_POSTLUDE_KIND
    )
    expected_fast_cleanup = (
        "action-consumes-two"
        if consuming_membership
        else "post-action-consumes-two"
    )
    expected_generic_cleanup = expected_fast_cleanup
    if (
        expected_profile is None
        or evidence.schema_version
        != GUARD_SELECTED_OPAQUE_BINARY_CALL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != (
            "clight-guard-selected-opaque-binary-call-observation-"
            "kernel-checked"
        )
        or evidence.helper is not None
        or not evidence.operation
        or not evidence.value_domain
        or not evidence.source_variant
        or re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*", evidence.selected_leaf
        ) is None
        or re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*", evidence.fast_entry_symbol
        ) is None
        or evidence.call_abi_profile not in {
            OPAQUE_BINARY_PYOBJECT_PAIR_ABI,
            OPAQUE_BINARY_PYSETOBJECT_FIRST_ABI,
        }
        or evidence.fast_source_file != "Python/bytecodes.c"
        or not (
            1 <= evidence.fast_source_line <= evidence.fast_source_end_line
        )
        or not evidence.generic_wrapper_symbol
        or not evidence.generic_dispatch_symbol
        or not evidence.source_normalization_profile
        or not required_roles <= set(roles)
        or len(set(roles)) != len(roles)
        or role_symbols.get("fast-action-entry")
        != evidence.fast_entry_symbol
        or role_symbols.get("fast-selected-leaf-route")
        != evidence.selected_leaf
        or role_symbols.get("generic-selected-leaf-route")
        != evidence.selected_leaf
        or any(
            not source_file
            or start < 1
            or end < start
            or sha256_pattern.fullmatch(content_hash) is None
            for _role, _symbol, source_file, start, end, content_hash
            in evidence.source_normalization_bindings
        )
        or not evidence.runtime_guard_source_bindings
        or any(
            source_file != "Python/bytecodes.c"
            or source_line < 1
            or sha256_pattern.fullmatch(content_hash) is None
            for _uop, _offset, source_file, source_line, content_hash
            in evidence.runtime_guard_source_bindings
        )
        or not evidence.installation_source_facts
        or not any(taken for _condition, taken in evidence.installation_source_facts)
        or not evidence.fast_postlude_source_protocol
        or not evidence.generic_postlude_source_protocol
        or (
            evidence.observation_model_id,
            evidence.canonical_postlude_profile,
        ) != expected_profile
        or generated.canonical_kind != expected_generated_kind
        or generated.canonical_profile != evidence.canonical_postlude_profile
        or generated.fast.action_marker == ""
        or generated.fast.cleanup_realization != expected_fast_cleanup
        or generated.generic.action_marker
        != "_" + generated.generic.target
        or generated.generic.cleanup_realization
        != expected_generic_cleanup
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
            "invalid or overstated guard-selected opaque-binary receipt"
        )


def validate_guard_selected_opaque_binary_call_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedOpaqueBinaryCallClightEvidence,
) -> None:
    """Bind a family-neutral opaque-binary receipt to current RuleIR."""

    validate_guard_selected_opaque_binary_call_clight_evidence(evidence)
    macro_effect, action_part = _macro_components(
        rule, evidence.result_observation_kind
    )
    current_guards = _runtime_guard_bindings(rule)
    derived_source_contract = (
        "compcert-guard-selected-opaque-binary-call:" + evidence.evidence_id
    )
    original_source_contract = f"trusted:uop:{rule.fast_action.uop}"
    action_effects = tuple(
        (item.primitive, item.classification)
        for item in rule.runtime_effects
        if item.uop == rule.fast_action.uop
    )
    consuming_membership = (
        evidence.result_observation_kind
        == OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION
    )
    expected_outputs = 1 if consuming_membership else 3
    expected_action_effect = (
        ("ERROR_IF", "python_exception")
        if consuming_membership
        else ("ERROR_NO_POP", "python_exception")
    )
    if (
        rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or len(rule.fast_action.inputs) != 2
        or len(rule.fast_action.outputs) != expected_outputs
        or re.search(
            rf"\b{re.escape(evidence.fast_entry_symbol)}\s*\(",
            rule.fast_action.body,
        ) is None
        or rule.fast_action.source_line != evidence.fast_source_line
        or action_part.body_text != rule.fast_action.body
        or action_part.body_sha256 != evidence.fast_body_sha256
        or action_part.body_sha256 != evidence.fast_macro_body_sha256
        or current_guards != evidence.runtime_guard_source_bindings
        or evidence.generated_postlude_ir.fast.target != rule.name
        or evidence.generated_postlude_ir.fast.action_marker
        != rule.fast_action.uop
        or evidence.generated_postlude_ir.generic.target
        != rule.deopt.target
        or macro_effect.semantic_sha256
        != evidence.macro_effect_semantic_sha256
        or macro_effect.source_witness_sha256
        != evidence.macro_effect_source_witness_sha256
        or action_effects != (expected_action_effect,)
        or tuple(rule.runtime_effects)
        != tuple(
            effect
            for effect in rule.runtime_effects
            if effect.uop == rule.fast_action.uop
        )
        or rule.fast_action.trusted_contract
        not in {original_source_contract, derived_source_contract}
    ):
        raise CompCertBridgeError(
            "opaque-binary Clight receipt does not bind the current RuleIR"
        )
