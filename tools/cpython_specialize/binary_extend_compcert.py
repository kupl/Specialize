from __future__ import annotations

"""CompCert certificates for guard-selected ``BINARY_OP_EXTEND`` rows.

The specialized opcode contains a descriptor table whose selected row is a
runtime value.  This module therefore certifies rows, not helper meanings.
For every row whose source-derived relation proves that generic dispatch and
the cached action reach the same C leaf, it compiles two independently named
wrappers that call that opaque leaf and checks their Clight execution
agreement in Rocq.

Partial coverage is intentionally useful evidence but never a whole-opcode
contract: ``contract_derivation_ready`` becomes true only when every row in
the descriptor table has a checked certificate.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil

from .binary_extend_relational_ir import (
    BinaryExtendRelationalIR,
    BinaryExtendRowRelation,
)
from .compcert_bridge import (
    CompCertBridgeError,
    CompCertToolchain,
    _ALLOWED_COMPCERT_AXIOMS,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)


BINARY_EXTEND_RELATIONAL_CLIGHT_EVIDENCE_SCHEMA_VERSION = 3
BINARY_EXTEND_RELATIONAL_OBSERVATION_MODEL_ID = (
    "cpython.binary-extend.guard-selected-c-observation.v2"
)
BINARY_EXTEND_AGGREGATE_MODULE = "BinaryExtendAllRowsCertificate"
BINARY_EXTEND_AGGREGATE_THEOREM = (
    "all_descriptor_rows_execution_agreement"
)
BINARY_EXTEND_PROJECTED_AGGREGATE_THEOREM = (
    "all_descriptor_rows_projected_observation_agreement"
)
_SHARED_C_LEAF_RELATION_KINDS = frozenset({
    "guard-selected-exact-type-sequence-shared-c-leaf",
    "guard-selected-exact-type-number-shared-c-leaf",
    "guard-selected-exact-types-repeat-shared-c-leaf",
    "guard-selected-mixed-float-c-payload-shared-boxer",
    "guard-selected-compact-bitwise-c-payload-equivalent-boxers",
})


class BinaryExtendCompCertError(ValueError):
    pass


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            default=lambda item: asdict(item),
        ).encode()
    ).hexdigest()


def _identifier(value: str) -> str:
    result = re.sub(r"[^A-Za-z0-9_]", "_", value)
    if not result or result[0].isdigit():
        result = "_" + result
    return result


def render_binary_extend_row_slice(row: BinaryExtendRowRelation) -> str:
    """Render the observable row-local relation with an opaque action leaf."""

    leaf = row.selected_generic_leaf
    if (
        row.status != "source-derived-ready"
        or row.relation_kind not in _SHARED_C_LEAF_RELATION_KINDS
        or leaf is None
        or row.source_binding is None
        or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", leaf) is None
    ):
        raise BinaryExtendCompCertError(
            "binary-extend row lacks a source-derived shared C leaf"
        )
    if row.relation_kind == (
        "guard-selected-compact-bitwise-c-payload-equivalent-boxers"
    ):
        boxer = row.result_boxer
        operation_by_operator = {
            "&": "bitwise-and",
            "^": "bitwise-xor",
            "|": "bitwise-or",
        }
        if (
            boxer != "_CRIS_PyLong_FromSignedWord_Observation"
            or row.c_operator not in operation_by_operator
            or operation_by_operator[row.c_operator]
            != row.semantic_operation
            or row.guard_operand_kinds
            != ("exact-compact-long", "exact-compact-long")
            or row.selected_leaf_arguments != ("lhs", "rhs")
            or "both-routes-box-identical-bitwise-C-payload"
            not in row.normalization_obligations
        ):
            raise BinaryExtendCompCertError(
                "compact-bitwise row lacks a resolved C normalization"
            )
        body = (
            "{\n"
            f"    return {boxer}(left {row.c_operator} right);\n"
            "}"
        )
        return (
            "#include <stdint.h>\n\n"
            "typedef struct _object PyObject;\n\n"
            f"extern PyObject *{boxer}(int64_t payload);\n\n"
            "PyObject *_CRISFast(int64_t left, int64_t right)\n"
            f"{body}\n\n"
            "PyObject *_CRISGeneric(int64_t left, int64_t right)\n"
            f"{body}\n"
        )
    if row.relation_kind == (
        "guard-selected-mixed-float-c-payload-shared-boxer"
    ):
        boxer = row.result_boxer
        operation_by_operator = {
            "+": "add",
            "-": "subtract",
            "*": "multiply",
            "/": "true-divide",
        }
        if (
            boxer != "PyFloat_FromDouble"
            or row.c_operator not in operation_by_operator
            or operation_by_operator[row.c_operator]
            != row.semantic_operation
            or row.guard_operand_kinds
            not in {
                ("exact-float", "exact-compact-long"),
                ("exact-compact-long", "exact-float"),
            }
            or row.selected_leaf_arguments != ("lhs", "rhs")
            or "both-routes-call-PyFloat_FromDouble-with-identical-payload"
            not in row.normalization_obligations
        ):
            raise BinaryExtendCompCertError(
                "mixed-float row lacks a resolved guarded C normalization"
            )
        expression = (
            f"float_value {row.c_operator} (double)int_value"
            if row.guard_operand_kinds[0] == "exact-float"
            else f"(double)int_value {row.c_operator} float_value"
        )
        body = (
            "{\n"
            f"    return {boxer}({expression});\n"
            "}"
        )
        return (
            "#include <stdint.h>\n\n"
            "typedef struct _object PyObject;\n\n"
            f"extern PyObject *{boxer}(double value);\n\n"
            "PyObject *_CRISFast(double float_value, int64_t int_value)\n"
            f"{body}\n\n"
            "PyObject *_CRISGeneric(double float_value, int64_t int_value)\n"
            f"{body}\n"
        )
    if row.relation_kind == (
        "guard-selected-exact-types-repeat-shared-c-leaf"
    ):
        if row.selected_leaf_arguments not in {
            ("lhs", "count(rhs)"),
            ("rhs", "count(lhs)"),
        }:
            raise BinaryExtendCompCertError(
                "repeat relation has an unresolved operand projection"
            )
        sequence = row.selected_leaf_arguments[0]
        body = (
            "{\n"
            "    if (count == -1 && count_error) {\n"
            "        return (PyObject *)0;\n"
            "    }\n"
            f"    return {leaf}({sequence}, count);\n"
            "}"
        )
        return (
            "typedef struct _object PyObject;\n\n"
            f"extern PyObject *{leaf}(PyObject *sequence, long count);\n\n"
            "PyObject *_CRISFast(PyObject *lhs, PyObject *rhs, "
            f"long count, int count_error)\n{body}\n\n"
            "PyObject *_CRISGeneric(PyObject *lhs, PyObject *rhs, "
            f"long count, int count_error)\n{body}\n"
        )
    if leaf != row.action or row.selected_leaf_arguments != ("lhs", "rhs"):
        raise BinaryExtendCompCertError(
            "direct shared-leaf relation changed its operand projection"
        )
    body = "{\n" f"    return {leaf}(left, right);\n" "}"
    return (
        "typedef struct _object PyObject;\n\n"
        f"extern PyObject *{leaf}(PyObject *left, PyObject *right);\n\n"
        f"PyObject *_CRISFast(PyObject *left, PyObject *right)\n{body}\n\n"
        f"PyObject *_CRISGeneric(PyObject *left, PyObject *right)\n{body}\n"
    )


@dataclass(frozen=True)
class BinaryExtendRowClightCertificate:
    row_index: int
    row_semantic_sha256: str
    row_source_line: int
    oparg: str
    lhs_type: str
    rhs_type: str
    shared_leaf: str
    generic_provider: str
    number_slots: tuple[str, ...]
    sequence_slots: tuple[str, ...]
    selected_leaf_arguments: tuple[str, ...]
    relation_kind: str
    source_effect_semantic_sha256: str
    source_content_sha256: str
    interprocedural_binding_sha256: str
    source_text_bindings_sha256: str
    generated_module: str
    c_slice_sha256: str
    clight_ast_sha256: str
    rocq_certificate_sha256: str
    rocq_identity_theorem: str
    rocq_fast_globalenv_theorem: str
    rocq_generic_globalenv_theorem: str
    rocq_relational_theorem: str
    rocq_axioms: tuple[str, ...]

    @property
    def semantic_sha256(self) -> str:
        return _digest(asdict(self))


@dataclass(frozen=True)
class BinaryExtendRelationalClightEvidence:
    schema_version: int
    evidence_id: str
    status: str
    cpython_version: str
    commit: str
    descriptor_table_sha256: str
    relational_ir_sha256: str
    row_count: int
    checked_row_count: int
    unresolved_row_count: int
    checked_row_semantic_sha256s: tuple[str, ...]
    unresolved_row_semantic_sha256s: tuple[str, ...]
    certificates: tuple[BinaryExtendRowClightCertificate, ...]
    observation_model_id: str
    compcert_version: str
    clightgen_executable_sha256: str
    rocq_common_proof_sha256: str
    rocq_common_proof_module: str
    rocq_aggregate_certificate_sha256: str | None
    rocq_aggregate_module: str | None
    rocq_aggregate_theorem: str | None
    rocq_projected_aggregate_theorem: str | None
    rocq_axioms: tuple[str, ...]
    contract_derivation_ready: bool

    def identity_payload(self) -> dict[str, object]:
        payload = asdict(self)
        del payload["evidence_id"]
        return payload

    def expected_evidence_id(self) -> str:
        return _digest(self.identity_payload())

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    @property
    def source_provenance(self) -> tuple[str, ...]:
        return tuple(
            "Python/specialize.c:"
            f"{certificate.row_source_line}:binary-extend-guard-selected-row:"
            f"{certificate.row_semantic_sha256}:"
            f"source-effect={certificate.source_effect_semantic_sha256}:"
            f"clight={certificate.clight_ast_sha256}:"
            f"evidence={self.evidence_id}"
            for certificate in self.certificates
        )


def binary_extend_relational_clight_evidence_from_dict(
    payload: dict[str, object],
) -> BinaryExtendRelationalClightEvidence:
    """Decode the content-addressed on-disk evidence cache."""

    try:
        certificate_payloads = payload["certificates"]
        if not isinstance(certificate_payloads, list):
            raise TypeError("certificates must be a list")
        certificates: list[BinaryExtendRowClightCertificate] = []
        for item in certificate_payloads:
            if not isinstance(item, dict):
                raise TypeError("certificate must be an object")
            certificate = dict(item)
            for field in (
                "number_slots",
                "sequence_slots",
                "selected_leaf_arguments",
                "rocq_axioms",
            ):
                certificate[field] = tuple(certificate[field])
            certificates.append(BinaryExtendRowClightCertificate(
                **certificate
            ))
        decoded = dict(payload)
        decoded["certificates"] = tuple(certificates)
        for field in (
            "checked_row_semantic_sha256s",
            "unresolved_row_semantic_sha256s",
            "rocq_axioms",
        ):
            decoded[field] = tuple(decoded[field])
        return BinaryExtendRelationalClightEvidence(**decoded)
    except (KeyError, TypeError, ValueError) as error:
        raise BinaryExtendCompCertError(
            "invalid binary-extend evidence cache"
        ) from error


def _cached_binary_extend_relational_clight_evidence(
    *,
    output_dir: Path,
    relational_ir: BinaryExtendRelationalIR,
    toolchain: CompCertToolchain,
) -> BinaryExtendRelationalClightEvidence | None:
    cache_path = output_dir / "BinaryExtendRelationalClightEvidence.json"
    if not cache_path.is_file():
        return None
    try:
        payload = json.loads(cache_path.read_text())
        if not isinstance(payload, dict):
            return None
        evidence = binary_extend_relational_clight_evidence_from_dict(payload)
        validate_binary_extend_relational_clight_evidence(
            evidence,
            relational_ir=relational_ir,
        )
        if (
            evidence.compcert_version != toolchain.version
            or evidence.clightgen_executable_sha256
            != _sha256_file(toolchain.clightgen)
        ):
            return None
        common_path = (
            output_dir / "common" / "CompCertIdenticalActionObservation.v"
        )
        aggregate_path = (
            output_dir / "generated" / f"{BINARY_EXTEND_AGGREGATE_MODULE}.v"
        )
        if (
            not common_path.is_file()
            or _sha256_file(common_path)
            != evidence.rocq_common_proof_sha256
            or not aggregate_path.is_file()
            or not aggregate_path.with_suffix(".vo").is_file()
            or _sha256_file(aggregate_path)
            != evidence.rocq_aggregate_certificate_sha256
        ):
            return None
        generated_dir = output_dir / "generated"
        for certificate in evidence.certificates:
            stem = certificate.generated_module
            c_path = generated_dir / f"{stem}.c"
            clight_path = generated_dir / f"{stem}.v"
            certificate_path = generated_dir / f"{stem}Certificate.v"
            if (
                not c_path.is_file()
                or not clight_path.is_file()
                or not clight_path.with_suffix(".vo").is_file()
                or not certificate_path.is_file()
                or not certificate_path.with_suffix(".vo").is_file()
                or _sha256_file(c_path) != certificate.c_slice_sha256
                or _sha256_file(clight_path) != certificate.clight_ast_sha256
                or _sha256_file(certificate_path)
                != certificate.rocq_certificate_sha256
            ):
                return None
        return evidence
    except (
        BinaryExtendCompCertError,
        OSError,
        json.JSONDecodeError,
    ):
        return None


def validate_binary_extend_relational_clight_evidence(
    evidence: BinaryExtendRelationalClightEvidence,
    *,
    relational_ir: BinaryExtendRelationalIR | None = None,
) -> None:
    sha256_pattern = re.compile(r"[0-9a-f]{64}")
    certificates = evidence.certificates
    checked_hashes = tuple(
        certificate.row_semantic_sha256 for certificate in certificates
    )
    all_hashes = (
        evidence.descriptor_table_sha256,
        evidence.relational_ir_sha256,
        evidence.clightgen_executable_sha256,
        evidence.rocq_common_proof_sha256,
        *(
            (evidence.rocq_aggregate_certificate_sha256,)
            if evidence.rocq_aggregate_certificate_sha256 is not None
            else ()
        ),
        *evidence.checked_row_semantic_sha256s,
        *evidence.unresolved_row_semantic_sha256s,
        *(
            item
            for certificate in certificates
            for item in (
                certificate.row_semantic_sha256,
                certificate.source_effect_semantic_sha256,
                certificate.source_content_sha256,
                certificate.interprocedural_binding_sha256,
                certificate.source_text_bindings_sha256,
                certificate.c_slice_sha256,
                certificate.clight_ast_sha256,
                certificate.rocq_certificate_sha256,
                certificate.semantic_sha256,
            )
        ),
    )
    complete = evidence.checked_row_count == evidence.row_count
    if (
        evidence.schema_version
        != BINARY_EXTEND_RELATIONAL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        not in {
            "partial-row-clight-observation-kernel-checked",
            "complete-row-clight-observation-kernel-checked",
        }
        or evidence.status
        != (
            "complete-row-clight-observation-kernel-checked"
            if complete
            else "partial-row-clight-observation-kernel-checked"
        )
        or evidence.row_count < 1
        or evidence.checked_row_count != len(certificates)
        or evidence.unresolved_row_count
        != evidence.row_count - evidence.checked_row_count
        or checked_hashes != evidence.checked_row_semantic_sha256s
        or len(set(checked_hashes)) != len(checked_hashes)
        or len(evidence.unresolved_row_semantic_sha256s)
        != evidence.unresolved_row_count
        or set(checked_hashes).intersection(
            evidence.unresolved_row_semantic_sha256s
        )
        or len(set(evidence.unresolved_row_semantic_sha256s))
        != len(evidence.unresolved_row_semantic_sha256s)
        or tuple(certificate.row_index for certificate in certificates)
        != tuple(sorted(certificate.row_index for certificate in certificates))
        or any(
            certificate.relation_kind not in _SHARED_C_LEAF_RELATION_KINDS
            or certificate.row_source_line < 1
            or certificate.shared_leaf == ""
            or (
                certificate.relation_kind
                == "guard-selected-exact-types-repeat-shared-c-leaf"
                and certificate.selected_leaf_arguments
                not in {
                    ("lhs", "count(rhs)"),
                    ("rhs", "count(lhs)"),
                }
            )
            or (
                certificate.relation_kind
                != "guard-selected-exact-types-repeat-shared-c-leaf"
                and certificate.selected_leaf_arguments != ("lhs", "rhs")
            )
            or certificate.rocq_identity_theorem
            != "extracted_fast_generic_clight_identity"
            or certificate.rocq_fast_globalenv_theorem
            != "extracted_fast_globalenv_binding"
            or certificate.rocq_generic_globalenv_theorem
            != "extracted_generic_globalenv_binding"
            or certificate.rocq_relational_theorem
            != "extracted_action_execution_agreement"
            or not set(certificate.rocq_axioms)
            <= _ALLOWED_COMPCERT_AXIOMS
            for certificate in certificates
        )
        or evidence.observation_model_id
        != BINARY_EXTEND_RELATIONAL_OBSERVATION_MODEL_ID
        or evidence.rocq_common_proof_module
        != "CompCertIdenticalActionObservation"
        or (
            complete
            and (
                evidence.rocq_aggregate_module
                != BINARY_EXTEND_AGGREGATE_MODULE
                or evidence.rocq_aggregate_theorem
                != BINARY_EXTEND_AGGREGATE_THEOREM
                or evidence.rocq_projected_aggregate_theorem
                != BINARY_EXTEND_PROJECTED_AGGREGATE_THEOREM
                or evidence.rocq_aggregate_certificate_sha256 is None
            )
        )
        or (
            not complete
            and any(item is not None for item in (
                evidence.rocq_aggregate_certificate_sha256,
                evidence.rocq_aggregate_module,
                evidence.rocq_aggregate_theorem,
                evidence.rocq_projected_aggregate_theorem,
            ))
        )
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or set(evidence.rocq_axioms)
        != set().union(*(set(item.rocq_axioms) for item in certificates))
        or evidence.contract_derivation_ready != complete
        or any(sha256_pattern.fullmatch(item) is None for item in all_hashes)
        or evidence.evidence_id != evidence.expected_evidence_id()
    ):
        raise BinaryExtendCompCertError(
            "invalid or overstated binary-extend relational Clight evidence"
        )

    if relational_ir is not None:
        relational_ir.validate()
        ready = tuple(
            row for row in relational_ir.rows
            if row.status == "source-derived-ready"
        )
        unresolved = tuple(
            row for row in relational_ir.rows
            if row.status != "source-derived-ready"
        )
        if (
            evidence.cpython_version != relational_ir.cpython_version
            or evidence.commit != relational_ir.commit
            or evidence.descriptor_table_sha256
            != relational_ir.descriptor_table_sha256
            or evidence.relational_ir_sha256 != relational_ir.semantic_sha256
            or evidence.row_count != relational_ir.row_count
            or evidence.checked_row_semantic_sha256s
            != tuple(row.semantic_sha256 for row in ready)
            or evidence.unresolved_row_semantic_sha256s
            != tuple(row.semantic_sha256 for row in unresolved)
            or tuple(certificate.row_index for certificate in certificates)
            != tuple(row.row_index for row in ready)
        ):
            raise BinaryExtendCompCertError(
                "binary-extend Clight evidence does not bind its relational IR"
            )


def render_binary_extend_aggregate_certificate(
    *,
    relational_ir: BinaryExtendRelationalIR,
    certificates: tuple[BinaryExtendRowClightCertificate, ...],
) -> str:
    """Combine every row certificate into one kernel-visible relation.

    The aggregate deliberately leaves the observation quotient universally
    quantified.  Equality of the Clight execution relations therefore lifts
    through *any* caller-selected observable projection; no Python-level
    denotation of an opaque helper is assumed here.
    """

    relational_ir.validate()
    if (
        not certificates
        or tuple(certificate.row_index for certificate in certificates)
        != tuple(range(relational_ir.row_count))
        or tuple(certificate.row_semantic_sha256 for certificate in certificates)
        != tuple(row.semantic_sha256 for row in relational_ir.rows)
    ):
        raise BinaryExtendCompCertError(
            "aggregate certificate requires complete ordered row evidence"
        )

    imports = "\n".join(
        "From ClightGenerated Require Import "
        f"{certificate.generated_module}Certificate."
        for certificate in certificates
    )
    constructors = "\n".join(
        (
            "  | CertifiedDescriptorRow"
            f"{certificate.row_index} : certified_descriptor_row"
        )
        for certificate in certificates
    )
    row_index_cases = "\n".join(
        (
            f"  | CertifiedDescriptorRow{certificate.row_index} => "
            f"{certificate.row_index}%nat"
        )
        for certificate in certificates
    )
    row_hash_cases = "\n".join(
        (
            f"  | CertifiedDescriptorRow{certificate.row_index} => "
            f'"{certificate.row_semantic_sha256}"'
        )
        for certificate in certificates
    )

    def execution_cases(*, fast: bool) -> str:
        member = (
            "ciap_fast_function" if fast else "ciap_generic_function"
        )
        return "\n".join(
            (
                f"  | CertifiedDescriptorRow{certificate.row_index} =>\n"
                "      identical_action_execution Clight.function_entry2\n"
                f"        {certificate.generated_module}Certificate."
                "extracted_action_globalenv\n"
                f"        (Clight.fn_body ({member}\n"
                f"          {certificate.generated_module}Certificate."
                "extracted_checked_identical_action_pair))\n"
                "        (eai_environment input)\n"
                "        (eai_temporary_environment input)\n"
                "        (eai_memory input)\n"
                "        (eao_trace observation)\n"
                "        (eao_temporary_environment observation)\n"
                "        (eao_memory observation)\n"
                "        (eao_outcome observation)"
            )
            for certificate in certificates
        )

    agreement_cases = "\n".join(
        (
            f"  - apply {certificate.generated_module}Certificate."
            "extracted_action_execution_agreement."
        )
        for certificate in certificates
    )
    return f'''From Stdlib Require Import Lia List String.
From compcert Require Import Clight ClightBigstep Events Memory.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
{imports}

Open Scope string_scope.

Inductive certified_descriptor_row : Type :=
{constructors}.

Definition certified_descriptor_count : nat := {len(certificates)}%nat.
Definition certified_descriptor_table_sha256 : string :=
  "{relational_ir.descriptor_table_sha256}".

Definition certified_descriptor_row_index
    (row : certified_descriptor_row) : nat :=
  match row with
{row_index_cases}
  end.

Definition certified_descriptor_row_semantic_sha256
    (row : certified_descriptor_row) : string :=
  match row with
{row_hash_cases}
  end.

Record extracted_action_input : Type := {{
  eai_environment : Clight.env;
  eai_temporary_environment : Clight.temp_env;
  eai_memory : Memory.Mem.mem;
}}.

Record extracted_action_observation : Type := {{
  eao_trace : Events.trace;
  eao_temporary_environment : Clight.temp_env;
  eao_memory : Memory.Mem.mem;
  eao_outcome : ClightBigstep.outcome;
}}.

Definition descriptor_row_fast_execution
    (row : certified_descriptor_row)
    (input : extracted_action_input)
    (observation : extracted_action_observation) : Prop :=
  match row with
{execution_cases(fast=True)}
  end.

Definition descriptor_row_generic_execution
    (row : certified_descriptor_row)
    (input : extracted_action_input)
    (observation : extracted_action_observation) : Prop :=
  match row with
{execution_cases(fast=False)}
  end.

Theorem {BINARY_EXTEND_AGGREGATE_THEOREM} :
  forall row input observation,
    descriptor_row_fast_execution row input observation <->
    descriptor_row_generic_execution row input observation.
Proof.
  intros row input observation.
  destruct row; cbn.
{agreement_cases}
Qed.

Definition projected_execution {{Observation : Type}}
    (execute : extracted_action_input -> extracted_action_observation -> Prop)
    (project : extracted_action_observation -> Observation)
    (input : extracted_action_input) (observed : Observation) : Prop :=
  exists raw_observation,
    and (execute input raw_observation)
      (project raw_observation = observed).

Theorem {BINARY_EXTEND_PROJECTED_AGGREGATE_THEOREM} :
  forall (Observation : Type)
    (project : extracted_action_observation -> Observation)
    row input observed,
    projected_execution (descriptor_row_fast_execution row)
      project input observed <->
    projected_execution (descriptor_row_generic_execution row)
      project input observed.
Proof.
  intros Observation project row input observed.
  split; intros [raw_observation [Hexecute Hproject]].
  - exists raw_observation. split.
    + apply (proj1 ({BINARY_EXTEND_AGGREGATE_THEOREM}
        row input raw_observation)). exact Hexecute.
    + exact Hproject.
  - exists raw_observation. split.
    + apply (proj2 ({BINARY_EXTEND_AGGREGATE_THEOREM}
        row input raw_observation)). exact Hexecute.
    + exact Hproject.
Qed.

Theorem all_descriptor_rows_covered :
  forall row,
    certified_descriptor_row_index row < certified_descriptor_count.
Proof.
  intros row. destruct row;
    unfold certified_descriptor_row_index, certified_descriptor_count;
    lia.
Qed.

Print Assumptions {BINARY_EXTEND_AGGREGATE_THEOREM}.
Print Assumptions {BINARY_EXTEND_PROJECTED_AGGREGATE_THEOREM}.
'''


def build_binary_extend_relational_clight_evidence(
    *,
    project_root: Path,
    relational_ir: BinaryExtendRelationalIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> BinaryExtendRelationalClightEvidence:
    """Kernel-check every currently source-derived row relation."""

    relational_ir.validate()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    generated_dir = output_dir / "generated"
    common_dir = output_dir / "common"
    generated_dir.mkdir(parents=True, exist_ok=True)
    common_dir.mkdir(parents=True, exist_ok=True)
    cached = _cached_binary_extend_relational_clight_evidence(
        output_dir=output_dir,
        relational_ir=relational_ir,
        toolchain=toolchain,
    )
    if cached is not None:
        return cached

    common_source = (
        project_root
        / "tools/cpython_specialize/compcert/"
        "CompCertIdenticalActionObservation.v"
    )
    if not common_source.is_file():
        raise BinaryExtendCompCertError(
            f"common identical-action proof is missing: {common_source}"
        )
    common_copy = common_dir / common_source.name
    shutil.copyfile(common_source, common_copy)
    common_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            common_copy.name,
        ],
        cwd=common_dir,
    )

    certificates: list[BinaryExtendRowClightCertificate] = []
    all_axioms = set(common_axioms)
    for row in relational_ir.rows:
        if row.status != "source-derived-ready":
            continue
        if row.source_binding is None:
            raise BinaryExtendCompCertError(
                f"ready binary-extend row {row.row_index} lacks source binding"
            )
        slice_text = render_binary_extend_row_slice(row)
        stem = (
            f"BinaryExtendRow{row.row_index}"
            f"{_identifier(row.action).removeprefix('_')}Clight"
        )
        c_path = generated_dir / f"{stem}.c"
        c_path.write_text(slice_text)
        clightgen_axioms = _run(
            [str(toolchain.clightgen), "-normalize", c_path.name],
            cwd=generated_dir,
        )
        clight_path = generated_dir / f"{stem}.v"
        if not clight_path.is_file():
            raise BinaryExtendCompCertError(
                f"clightgen did not produce AST for descriptor row {row.row_index}"
            )
        certificate_path = generated_dir / f"{stem}Certificate.v"
        certificate_path.write_text(render_identical_action_certificate(
            generated_module=stem
        ))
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
        row_axioms = tuple(sorted(
            set(clightgen_axioms)
            | set(common_axioms)
            | set(generated_axioms)
            | set(certificate_axioms)
        ))
        all_axioms.update(row_axioms)
        certificates.append(BinaryExtendRowClightCertificate(
            row_index=row.row_index,
            row_semantic_sha256=row.semantic_sha256,
            row_source_line=row.source_line,
            oparg=row.oparg,
            lhs_type=row.lhs_type,
            rhs_type=row.rhs_type,
            shared_leaf=(
                row.result_boxer
                if row.relation_kind in {
                    "guard-selected-mixed-float-c-payload-shared-boxer",
                    "guard-selected-compact-bitwise-c-payload-"
                    "equivalent-boxers",
                }
                else row.selected_generic_leaf
            ),
            generic_provider=row.generic_provider,
            number_slots=row.number_slots,
            sequence_slots=row.sequence_slots,
            selected_leaf_arguments=row.selected_leaf_arguments,
            relation_kind=row.relation_kind,
            source_effect_semantic_sha256=(
                row.source_binding.source_effect_semantic_hash
            ),
            source_content_sha256=row.source_binding.source_content_hash,
            interprocedural_binding_sha256=(
                row.source_binding.interprocedural_binding_hash
            ),
            source_text_bindings_sha256=_digest(row.source_text_bindings),
            generated_module=stem,
            c_slice_sha256=sha256(slice_text.encode()).hexdigest(),
            clight_ast_sha256=_sha256_file(clight_path),
            rocq_certificate_sha256=_sha256_file(certificate_path),
            rocq_identity_theorem="extracted_fast_generic_clight_identity",
            rocq_fast_globalenv_theorem="extracted_fast_globalenv_binding",
            rocq_generic_globalenv_theorem=(
                "extracted_generic_globalenv_binding"
            ),
            rocq_relational_theorem="extracted_action_execution_agreement",
            rocq_axioms=row_axioms,
        ))

    ready = tuple(
        row for row in relational_ir.rows
        if row.status == "source-derived-ready"
    )
    unresolved = tuple(
        row for row in relational_ir.rows
        if row.status != "source-derived-ready"
    )
    complete = len(ready) == relational_ir.row_count
    aggregate_path: Path | None = None
    if complete:
        aggregate_path = generated_dir / f"{BINARY_EXTEND_AGGREGATE_MODULE}.v"
        aggregate_path.write_text(render_binary_extend_aggregate_certificate(
            relational_ir=relational_ir,
            certificates=tuple(certificates),
        ))
        aggregate_axioms = _run(
            [
                str(toolchain.coqc),
                "-Q", str(common_dir), "CRISCompCert",
                "-Q", str(generated_dir), "ClightGenerated",
                aggregate_path.name,
            ],
            cwd=generated_dir,
        )
        all_axioms.update(aggregate_axioms)
    evidence = BinaryExtendRelationalClightEvidence(
        schema_version=(
            BINARY_EXTEND_RELATIONAL_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "complete-row-clight-observation-kernel-checked"
            if complete
            else "partial-row-clight-observation-kernel-checked"
        ),
        cpython_version=relational_ir.cpython_version,
        commit=relational_ir.commit,
        descriptor_table_sha256=relational_ir.descriptor_table_sha256,
        relational_ir_sha256=relational_ir.semantic_sha256,
        row_count=relational_ir.row_count,
        checked_row_count=len(ready),
        unresolved_row_count=len(unresolved),
        checked_row_semantic_sha256s=tuple(
            row.semantic_sha256 for row in ready
        ),
        unresolved_row_semantic_sha256s=tuple(
            row.semantic_sha256 for row in unresolved
        ),
        certificates=tuple(certificates),
        observation_model_id=(
            BINARY_EXTEND_RELATIONAL_OBSERVATION_MODEL_ID
        ),
        compcert_version=toolchain.version,
        clightgen_executable_sha256=_sha256_file(toolchain.clightgen),
        rocq_common_proof_sha256=_sha256_file(common_copy),
        rocq_common_proof_module=common_copy.stem,
        rocq_aggregate_certificate_sha256=(
            _sha256_file(aggregate_path)
            if aggregate_path is not None
            else None
        ),
        rocq_aggregate_module=(
            BINARY_EXTEND_AGGREGATE_MODULE if complete else None
        ),
        rocq_aggregate_theorem=(
            BINARY_EXTEND_AGGREGATE_THEOREM if complete else None
        ),
        rocq_projected_aggregate_theorem=(
            BINARY_EXTEND_PROJECTED_AGGREGATE_THEOREM
            if complete
            else None
        ),
        rocq_axioms=tuple(sorted(all_axioms)),
        contract_derivation_ready=complete,
    )
    evidence = replace(
        evidence,
        evidence_id=evidence.expected_evidence_id(),
    )
    validate_binary_extend_relational_clight_evidence(
        evidence,
        relational_ir=relational_ir,
    )
    (output_dir / "BinaryExtendRelationalClightEvidence.json").write_text(
        json.dumps(evidence.to_dict(), indent=2, sort_keys=True) + "\n"
    )
    return evidence
