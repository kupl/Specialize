"""Human-reviewed semantic contracts for CPython helper functions.

The source helper spelling is used only to find the contract supplied by a
reviewer.  Adapter synthesis consumes the name-independent semantic fields and
the Rocq witnesses below; it never infers semantics from the helper name.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
import re
from typing import Iterable


HELPER_SEMANTIC_CONTRACT_SCHEMA_VERSION = 3


class HelperSemanticContractError(ValueError):
    pass


@dataclass(frozen=True)
class RocqPureBinaryBinding:
    """Reviewed bridge from one *action* primitive to the Rocq model.

    Generic-opcode facts deliberately do not live in this record.  A helper
    contract says what the fast action does; it cannot also be proof authority
    for the generic path that the action is being compared with.
    """

    soundness_template_id: str
    generated_module: str
    template_module: str
    operation_name: str
    operation_term: str
    helper_term: str
    helper_contract_theorem: str
    guard_name: str
    precondition_name: str
    model_specialized_name: str


@dataclass(frozen=True)
class RocqLegacyGenericBinding:
    """Compatibility-only renderer data for pre-GenericPathIR proofs.

    This record is intentionally excluded from both helper semantic identity
    and helper binding identity.  New source-directed proofs must not consult
    it; it exists only while older renderers are migrated.
    """

    generic_name: str
    generic_agreement_theorem: str


@dataclass(frozen=True)
class HelperSemanticContract:
    """One explicit, human-owned source-helper semantic boundary.

    ``semantic_sha256`` excludes the source helper and source contract names;
    it identifies the reusable meaning.  ``binding_sha256`` additionally binds
    that meaning to the concrete C helper and Rocq witnesses.
    """

    schema_version: int
    source_helper: str
    source_contract: str
    semantic_id: str
    operation: str
    value_domain: str
    semantic_boundary: str
    macro_input_extent: tuple[int, int, int]
    macro_output_extent: tuple[int, int, int]
    input_arity: int
    output_arity: int
    guard_semantic_kind: str
    guard_offsets: tuple[int, ...]
    action_preconditions: tuple[tuple[str, tuple[int, ...]], ...]
    stack_protocol: str
    required_action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str], ...]
    action_exits: tuple[tuple[str, str], ...]
    contract_id: str
    rocq: RocqPureBinaryBinding
    legacy_generic_rocq: RocqLegacyGenericBinding | None = None
    semantic_sha256: str = ""
    binding_sha256: str = ""

    def with_identity(self) -> "HelperSemanticContract":
        semantic_payload = {
            "schema_version": self.schema_version,
            "semantic_id": self.semantic_id,
            "operation": self.operation,
            "value_domain": self.value_domain,
            "macro_input_extent": self.macro_input_extent,
            "macro_output_extent": self.macro_output_extent,
            "guard_semantic_kind": self.guard_semantic_kind,
            "guard_offsets": self.guard_offsets,
            "action_preconditions": self.action_preconditions,
            "required_action_features": self.required_action_features,
            "runtime_effects": self.runtime_effects,
            "action_exits": self.action_exits,
            "contract_id": self.contract_id,
        }
        semantic_sha256 = _digest(semantic_payload)
        # Only the concrete helper and the action-side Rocq bridge belong to
        # helper binding identity.  Legacy generic agreement is a different
        # source fact and must never contaminate this contract's authority.
        binding_payload = {
            "source_helper": self.source_helper,
            "source_contract": self.source_contract,
            "semantic_sha256": semantic_sha256,
            "source_action_abi": {
                "semantic_boundary": self.semantic_boundary,
                "input_arity": self.input_arity,
                "output_arity": self.output_arity,
                "stack_protocol": self.stack_protocol,
            },
            "rocq": asdict(self.rocq),
        }
        return replace(
            self,
            semantic_sha256=semantic_sha256,
            binding_sha256=_digest(binding_payload),
        )


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


def _validate_rocq_term(term: str, *, field: str) -> None:
    # Terms are reviewer-owned TCB data, but rejecting comments/commands keeps
    # a catalog entry from injecting arbitrary vernacular into generated files.
    if not term or re.search(r"[;\n]|\(\*|\*\)", term):
        raise HelperSemanticContractError(f"invalid Rocq {field}: {term!r}")


def validate_helper_semantic_contract(
    contract: HelperSemanticContract,
) -> None:
    if contract.schema_version != HELPER_SEMANTIC_CONTRACT_SCHEMA_VERSION:
        raise HelperSemanticContractError("unsupported helper contract schema")
    if not contract.source_helper or not contract.semantic_id:
        raise HelperSemanticContractError("helper contract lacks identity")
    source_contract_is_reviewed = (
        contract.source_contract == f"trusted:{contract.source_helper}"
    )
    source_contract_is_compcert = (
        (
            contract.semantic_boundary == "compcert-clight-observation"
            and re.fullmatch(
                r"compcert-clight:[0-9a-f]{64}", contract.source_contract
            )
            is not None
        )
        or (
            contract.semantic_boundary
            == "compcert-clight-shared-leaf-observation"
            and re.fullmatch(
                r"compcert-shared-leaf:[0-9a-f]{64}",
                contract.source_contract,
            )
            is not None
        )
    )
    if not (source_contract_is_reviewed or source_contract_is_compcert):
        raise HelperSemanticContractError(
            "source helper has neither a reviewed nor a CompCert-derived "
            "contract binding"
        )
    if contract.input_arity != 2 or contract.output_arity not in {1, 3}:
        raise HelperSemanticContractError("unsupported pure-binary arity")
    if (
        contract.macro_input_extent != (2, 0, 0)
        or contract.macro_output_extent != (1, 0, 0)
    ):
        raise HelperSemanticContractError(
            "pure-binary helper must denote a whole-macro 2-to-1 transition"
        )
    if contract.guard_offsets != (0, 1):
        raise HelperSemanticContractError(
            "pure-binary helper must guard TOS and NOS"
        )
    identified = contract.with_identity()
    if (
        contract.semantic_sha256 != identified.semantic_sha256
        or contract.binding_sha256 != identified.binding_sha256
    ):
        raise HelperSemanticContractError("helper contract identity drift")
    for field, term in asdict(contract.rocq).items():
        _validate_rocq_term(str(term), field=field)
    if contract.legacy_generic_rocq is not None:
        for field, term in asdict(contract.legacy_generic_rocq).items():
            _validate_rocq_term(str(term), field=f"legacy_generic.{field}")


def resolve_helper_semantic_contract(
    helper: str | None,
    contracts: Iterable[HelperSemanticContract],
    *,
    operation: str | None = None,
) -> HelperSemanticContract | None:
    """Resolve an explicitly reviewed source binding; never guess by name.

    ``operation`` is part of the lookup key because one C helper may implement
    more than one source operation.  The semantic operation still comes from
    extracted IR; it is not inferred from the helper spelling.
    """

    if helper is None:
        return None
    candidates = tuple(
        contract
        for contract in contracts
        if contract.source_helper == helper
        and (operation is None or contract.operation == operation)
    )
    if not candidates:
        return None
    if len(candidates) != 1:
        raise HelperSemanticContractError(
            f"ambiguous helper semantic contract: {helper}/{operation}"
        )
    validate_helper_semantic_contract(candidates[0])
    return candidates[0]


def _int_contract(
    operation: str,
    *,
    compact: bool,
) -> HelperSemanticContract:
    capitalized = operation.capitalize()
    if compact:
        source_helper = {
            "add": "_PyCompactLong_Add",
            "multiply": "_PyCompactLong_Multiply",
            "subtract": "_PyCompactLong_Subtract",
        }[operation]
        operation_name = f"{operation}_int"
        guard_name = {
            "add": "guard_add_int",
            "multiply": "guard_multiply_int",
            "subtract": "guard_subtract_int",
        }[operation]
        precondition_name = "fast_path_precondition"
        model_specialized_name = f"specialized_{operation}_int"
        template_module = "CompactIntBinaryTemplate"
        soundness_template_id = "pure.exact-compact-int-binary.v1"
        value_domain = "exact-compact-int"
        output_arity = 3
        action_preconditions = (
            ("exact-int", (1,)),
            ("exact-int", (0,)),
            ("compact-int-pair", (1, 0)),
        )
        stack_protocol = "binary-separate-cleanup"
        features: tuple[str, ...] = ()
        runtime_effects: tuple[tuple[str, str], ...] = ()
        action_exits = (("EXIT_IF", "non_raising_fallback"),)
        helper_contract = f"trusted_PyCompactLong_{capitalized}_contract"
        contract_id = f"cpython.compact-long.{operation}.v1"
    else:
        source_helper = {
            "add": "_PyLong_Add",
            "multiply": "_PyLong_Multiply",
            "subtract": "_PyLong_Subtract",
        }[operation]
        operation_name = f"{operation}_exact_int"
        guard_name = "guard_exact_int_binary"
        precondition_name = "exact_int_fast_path_precondition"
        model_specialized_name = f"specialized_{operation}_exact_int"
        template_module = "ExactIntBinaryTemplate"
        soundness_template_id = "pure.exact-int-consuming-binary.v1"
        value_domain = "exact-int"
        output_arity = 1
        action_preconditions = (
            ("exact-int", (1,)),
            ("exact-int", (0,)),
        )
        stack_protocol = "binary-consuming-action"
        features = ("close-input",)
        runtime_effects = (("ERROR_IF", "allocation_failure"),)
        action_exits = ()
        helper_contract = "fun _ _ => eq_refl"
        contract_id = f"cpython.long.{operation}.v1"
    operation_term = {
        "add": "Z.add",
        "multiply": "Z.mul",
        "subtract": "Z.sub",
    }[operation]
    contract = HelperSemanticContract(
        schema_version=HELPER_SEMANTIC_CONTRACT_SCHEMA_VERSION,
        source_helper=source_helper,
        source_contract=f"trusted:{source_helper}",
        semantic_id=f"python.{value_domain}.{operation}.v1",
        operation=operation,
        value_domain=value_domain,
        semantic_boundary="helper-call",
        macro_input_extent=(2, 0, 0),
        macro_output_extent=(1, 0, 0),
        input_arity=2,
        output_arity=output_arity,
        guard_semantic_kind=value_domain,
        guard_offsets=(0, 1),
        action_preconditions=action_preconditions,
        stack_protocol=stack_protocol,
        required_action_features=features,
        runtime_effects=runtime_effects,
        action_exits=action_exits,
        contract_id=contract_id,
        rocq=RocqPureBinaryBinding(
            soundness_template_id=soundness_template_id,
            generated_module=f"BinaryOp{capitalized}IntExtracted",
            template_module=template_module,
            operation_name=operation_name,
            operation_term=operation_term,
            helper_term=(
                f"trusted_PyCompactLong_{capitalized}"
                if compact
                else f"trusted_PyLong_{capitalized}"
            ),
            helper_contract_theorem=helper_contract,
            guard_name=guard_name,
            precondition_name=precondition_name,
            model_specialized_name=model_specialized_name,
        ),
        legacy_generic_rocq=RocqLegacyGenericBinding(
            generic_name=f"generic_binary_{operation}",
            generic_agreement_theorem=(
                f"generic_{operation}_exact_int_agrees"
            ),
        ),
    )
    return contract.with_identity()


DEFAULT_HELPER_SEMANTIC_CONTRACTS = tuple(
    _int_contract(operation, compact=compact)
    for compact in (True, False)
    for operation in ("add", "multiply", "subtract")
)
