from __future__ import annotations

"""Source-derived observation IR for general Python CALL frame transfer.

Unlike the exact-arity specialization, the general fast path does not use a
different unchecked helper.  Both it and the guard-selected ``_DO_CALL``
branch call ``_PyEvalFramePushAndInit`` with the same logical arguments.
That provider owns allocation, argument/default binding, reference transfer,
and Python exception construction.  We therefore keep its complete Clight
execution opaque and prove congruence of the two calls instead of assigning
the helper a handwritten Python meaning.

The IR below is deliberately source-directed.  It records the selected
generic branch only, proves the local ``args``/``arguments`` normalization,
and content-binds the common provider and the success/error boundaries.
Behavior in the generic vectorcall fallback remains outside the proof slice.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import TYPE_CHECKING

from .call_exact_frame_ir import (
    FrameSourceAtom,
    _atom_from_span,
    _binding,
    _compact,
    _contains_in_order,
    _define_span,
    _last_function_span,
    _span_text,
    _unique_region,
)
from .call_frame_component_construction import (
    CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION,
    PythonFrameCallConstructionReport,
)
from .extractor import analyze_cpython
from .ir import SpecializationRule
from .source_effect_ir import SourceEffect, SourceEffectIndex, SourceSpan

if TYPE_CHECKING:
    from .templates.evidence import ConstructionEvidence


CALL_GENERAL_FRAME_IR_SCHEMA_VERSION = 1
CALL_GENERAL_FRAME_GRAMMAR_ID = (
    "cpython.call.general-frame.shared-provider-observation.v1"
)


class CallGeneralFrameIRError(ValueError):
    pass


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


@dataclass(frozen=True)
class CallGeneralFrameTransferIR:
    schema_version: int
    grammar_id: str
    opcode: str
    variant_id: str
    semantic_kind: str
    argument_projection: str
    callable_projection: str
    self_projection: str
    bound_method_normalization: str
    macro_stack_boundary: str
    runtime_guard_profile: tuple[str, ...]
    observable_fields: tuple[str, ...]
    shared_provider_symbol: str
    provider_argument_alignment: tuple[tuple[str, str], ...]
    provider_observation_projection: str
    caller_stack_projection: str
    success_projection: str
    failure_projection: str
    recursion_projection: str
    continuation_projection: str
    fast_frame_entry_arguments: tuple[str, ...]
    generic_frame_entry_arguments: tuple[str, ...]
    generic_selected_branch_condition: str
    source_atoms: tuple[FrameSourceAtom, ...]
    action_binding_semantic_sha256: str
    generic_binding_semantic_sha256: str
    context_binding_semantic_sha256: str
    semantic_sha256: str
    binding_sha256: str

    def semantic_payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "grammar_id": self.grammar_id,
            "variant_id": self.variant_id,
            "semantic_kind": self.semantic_kind,
            "argument_projection": self.argument_projection,
            "callable_projection": self.callable_projection,
            "self_projection": self.self_projection,
            "bound_method_normalization": self.bound_method_normalization,
            "macro_stack_boundary": self.macro_stack_boundary,
            "runtime_guard_profile": self.runtime_guard_profile,
            "observable_fields": self.observable_fields,
            "shared_provider_symbol": self.shared_provider_symbol,
            "provider_argument_alignment": (
                self.provider_argument_alignment
            ),
            "provider_observation_projection": (
                self.provider_observation_projection
            ),
            "caller_stack_projection": self.caller_stack_projection,
            "success_projection": self.success_projection,
            "failure_projection": self.failure_projection,
            "recursion_projection": self.recursion_projection,
            "continuation_projection": self.continuation_projection,
            "source_atom_semantics": tuple(
                item.semantic_payload for item in self.source_atoms
            ),
            "action_binding_semantic_sha256": (
                self.action_binding_semantic_sha256
            ),
            "generic_binding_semantic_sha256": (
                self.generic_binding_semantic_sha256
            ),
            "context_binding_semantic_sha256": (
                self.context_binding_semantic_sha256
            ),
        }

    def binding_payload(self) -> dict[str, object]:
        return {
            "semantic_sha256": self.semantic_sha256,
            "opcode": self.opcode,
            "fast_frame_entry_arguments": self.fast_frame_entry_arguments,
            "generic_frame_entry_arguments": (
                self.generic_frame_entry_arguments
            ),
            "generic_selected_branch_condition": (
                self.generic_selected_branch_condition
            ),
            "source_atoms": tuple(asdict(item) for item in self.source_atoms),
        }

    def with_identity(self) -> "CallGeneralFrameTransferIR":
        semantic = _digest(self.semantic_payload())
        provisional = replace(self, semantic_sha256=semantic)
        return replace(
            provisional,
            binding_sha256=_digest(provisional.binding_payload()),
        )

    def validate(self) -> None:
        required_roles = {
            "installer-parameter-classifier",
            "installer-general-route",
            "fast-general-frame-action",
            "generic-selected-frame-branch",
            "shared-checked-frame-provider",
            "generic-inline-dispatch",
            "generic-recursion-entry",
        }
        variant_projection = {
            "direct-general": (
                "direct-general-frame",
                "input-callable",
                "input-self-or-null",
                "not-required",
                "explicit-action-inputs",
                (),
            ),
            "bound-general": (
                "bound-general-frame",
                "exact-bound-method.im_func",
                "exact-bound-method.im_self",
                "specialized-and-generic-expansion-agree",
                "explicit-action-inputs",
                (
                    "fast-bound-method-expansion",
                    "generic-bound-method-expansion",
                ),
            ),
            "direct-general-implicit-stack": (
                "direct-general-frame",
                "input-callable",
                "input-self-or-null",
                "not-required",
                "implicit-generated-stack-boundary",
                (),
            ),
            "bound-general-implicit-stack": (
                "bound-general-frame",
                "exact-bound-method.im_func",
                "exact-bound-method.im_self",
                "specialized-and-generic-expansion-agree",
                "implicit-generated-stack-boundary",
                (
                    "fast-bound-method-expansion",
                    "generic-bound-method-expansion",
                ),
            ),
        }.get(self.variant_id)
        expected_guard_profile = (
            ("exact-bound-method", "null-self-sentinel")
            if self.variant_id.startswith("bound-general")
            else ()
        ) + (
            "exact-python-function",
            "default-vectorcall-version-stable",
            "general-positional-arity",
            "recursion-remaining>1",
            "pep523-disabled",
        )
        if (
            self.schema_version != CALL_GENERAL_FRAME_IR_SCHEMA_VERSION
            or self.grammar_id != CALL_GENERAL_FRAME_GRAMMAR_ID
            or not self.opcode
            or variant_projection is None
            or self.semantic_kind != variant_projection[0]
            or self.argument_projection
            != "optional-self-prefix+ordered-positional-arguments"
            or self.callable_projection != variant_projection[1]
            or self.self_projection != variant_projection[2]
            or self.bound_method_normalization != variant_projection[3]
            or self.macro_stack_boundary != variant_projection[4]
            or self.runtime_guard_profile != expected_guard_profile
            or self.observable_fields
            != (
                "callable",
                "self-or-null",
                "ordered-positional-arguments",
                "total-argument-count",
                "provider-trace",
                "provider-temporaries",
                "provider-final-memory",
                "provider-returned-frame",
                "python-exception-state",
                "caller-stack-slots-after-provider",
                "return-offset-on-success",
                "recursion-after-success",
                "current-frame-on-success",
                "continuation-outcome",
            )
            or self.shared_provider_symbol != "_PyEvalFramePushAndInit"
            or self.provider_argument_alignment
            != (
                ("tstate", "tstate"),
                ("callable", "callable"),
                ("locals", "locals"),
                ("args", "arguments"),
                ("total_args", "total_args"),
                ("NULL", "NULL"),
                ("frame", "frame"),
            )
            or self.provider_observation_projection
            != "same-provider-full-clight-execution-set"
            or self.caller_stack_projection
            != "inputs-dead+sync-sp-on-provider-return"
            or self.success_projection
            != "same-frame+return-offset+recursion-entry+continuation"
            or self.failure_projection
            != "same-provider-null+python-exception+error-no-pop"
            or self.recursion_projection
            != "direct-decrement=checked-entry-under-remaining>1"
            or self.continuation_projection
            != "same-opaque-continuation-after-shared-provider"
            or len(self.fast_frame_entry_arguments) != 7
            or len(self.generic_frame_entry_arguments) != 7
            or not self.generic_selected_branch_condition
            or {item.role for item in self.source_atoms}
            != required_roles.union(variant_projection[5])
            or any(
                not item.symbol
                or not item.source_file
                or item.start_line <= 0
                or item.end_line < item.start_line
                or re.fullmatch(r"[0-9a-f]{64}", item.content_sha256)
                is None
                for item in self.source_atoms
            )
            or not self.action_binding_semantic_sha256
            or not self.generic_binding_semantic_sha256
            or not self.context_binding_semantic_sha256
            or self.semantic_sha256 != _digest(self.semantic_payload())
            or self.binding_sha256 != _digest(self.binding_payload())
        ):
            raise CallGeneralFrameIRError(
                "CALL general-frame IR is incomplete or inconsistent"
            )


def _selected_one(
    effects: tuple[SourceEffect, ...], predicate: object
) -> SourceEffect:
    assert callable(predicate)
    matches = tuple(effect for effect in effects if predicate(effect))
    if len(matches) != 1:
        raise CallGeneralFrameIRError(
            "selected generic general CALL transition changed"
        )
    return matches[0]


def _normalized_arguments(arguments: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(_compact(argument) for argument in arguments)


def derive_call_general_frame_ir(
    cpython_root: Path,
    rule: SpecializationRule,
    report: PythonFrameCallConstructionReport,
    construction_evidence: "ConstructionEvidence",
    *,
    source_index: SourceEffectIndex | None = None,
) -> CallGeneralFrameTransferIR:
    """Derive general CALL agreement without a handwritten helper contract."""

    root = cpython_root.resolve()
    variants = {
        "direct-general",
        "bound-general",
        "direct-general-implicit-stack",
        "bound-general-implicit-stack",
    }
    if (
        report.schema_version != CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION
        or (report.cpython_version, report.commit)
        != (rule.source.cpython_version, rule.source.commit)
        or construction_evidence.evidence_kind
        != "python-function-version-frame-entry"
        or construction_evidence.variant_id not in variants
        or rule.family != "CALL"
        or rule.deopt.target != "CALL"
    ):
        raise CallGeneralFrameIRError(
            "CALL general-frame inputs do not describe one general route"
        )
    matches = tuple(item for item in report.rules if item.target == rule.name)
    if len(matches) != 1:
        raise CallGeneralFrameIRError(
            f"CALL general-frame component is ambiguous for {rule.name}"
        )
    component = matches[0]
    bound = construction_evidence.variant_id.startswith("bound-general")
    implicit = construction_evidence.variant_id.endswith("-implicit-stack")
    expected_kind = (
        "bound-general-frame" if bound else "direct-general-frame"
    )
    if (
        component.semantic_kind != expected_kind
        or component.variant_id != construction_evidence.variant_id
        or "general" not in component.execution_protocol
        or "python-exception" not in component.execution_protocol
        or "frame-transfer" not in component.execution_protocol
    ):
        raise CallGeneralFrameIRError("CALL route is not general frame entry")

    if source_index is None:
        session = analyze_cpython(root)
        source_index = SourceEffectIndex.build_all(
            root, session.analyzer.lexer
        )

    action_binding = _binding(report, component.action_binding_capability)
    generic_binding = _binding(report, component.generic_binding_capability)
    context_binding = _binding(report, component.context_binding_capability)
    if not generic_binding.selected_source_spans:
        raise CallGeneralFrameIRError(
            "generic general CALL binding has no selected source slice"
        )

    action, action_regions, _ = source_index.action_graph(
        rule.name, max_call_depth=3
    )
    fast_entries = tuple(
        effect
        for region in action_regions
        for effect in region.effects
        if effect.kind == "call"
        and effect.atomic_contract_id == "frame-entry"
    )
    if len(fast_entries) != 1:
        raise CallGeneralFrameIRError(
            "fast general CALL frame provider is missing or ambiguous"
        )
    fast_entry = fast_entries[0]

    generic_regions = tuple(
        region
        for region in source_index.regions
        if region.provenance_name == "_DO_CALL"
        and region.span.source_file
        == generic_binding.source_spans[0].source_file
    )
    if len(generic_regions) != 1:
        raise CallGeneralFrameIRError("generic CALL action is ambiguous")
    generic_region = generic_regions[0]
    selected_lines = {
        line
        for span in generic_binding.selected_source_spans
        for line in range(span.start_line, span.end_line + 1)
    }
    selected_effects = tuple(
        effect
        for effect in generic_region.effects
        if effect.source_line in selected_lines
    )
    generic_entry = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "call"
        and effect.atomic_contract_id == "frame-entry",
    )
    if (
        fast_entry.subject != generic_entry.subject
        or fast_entry.subject != "_PyEvalFramePushAndInit"
        or _normalized_arguments(fast_entry.arguments)
        != (
            "tstate", "callable", "locals", "args", "total_args",
            "NULL", "frame",
        )
        or _normalized_arguments(generic_entry.arguments)
        != (
            "tstate", "callable", "locals", "arguments", "total_args",
            "NULL", "frame",
        )
    ):
        raise CallGeneralFrameIRError(
            "fast/generic general CALL no longer share one provider ABI"
        )

    total_init = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "write"
        and effect.subject.strip() == "total_args"
        and effect.value.replace(" ", "") == "=oparg",
    )
    argument_init = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "write"
        and effect.subject.strip() == "arguments"
        and effect.value.replace(" ", "") == "=args",
    )
    self_branch = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "branch"
        and "PyStackRef_IsNull" in effect.value
        and "self_or_null" in effect.value,
    )
    argument_shift = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "write"
        and effect.subject.strip() == "arguments"
        and effect.value.strip() == "--",
    )
    total_increment = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "write"
        and effect.subject.strip() == "total_args"
        and effect.value.strip() == "++",
    )
    null_branch = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "branch"
        and "new_frame" in effect.value
        and "NULL" in effect.value,
    )
    error_exit = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "call"
        and effect.atomic_contract_id == "exception-boundary"
        and effect.source_line == null_branch.source_line + 1,
    )
    return_write = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "write"
        and "return_offset" in effect.subject
        and "INSTRUCTION_SIZE" in effect.value,
    )
    dispatch = _selected_one(
        selected_effects,
        lambda effect: effect.kind == "call"
        and effect.atomic_contract_id == "checked-frame-dispatch",
    )
    ordered = (
        total_init,
        argument_init,
        self_branch,
        argument_shift,
        total_increment,
        generic_entry,
        null_branch,
        error_exit,
        return_write,
        dispatch,
    )
    if tuple(effect.ordinal for effect in ordered) != tuple(
        sorted(effect.ordinal for effect in ordered)
    ):
        raise CallGeneralFrameIRError(
            "selected generic general CALL transition order changed"
        )
    branch_conditions = tuple(dict.fromkeys(
        effect.branch_conditions[0]
        for effect in generic_region.effects
        if effect.source_line in selected_lines
        and effect.branch_conditions
        and effect.branch_directions
        and effect.branch_directions[0] == "true"
        and "vectorcall" in effect.branch_conditions[0]
    ))
    if len(branch_conditions) != 1:
        raise CallGeneralFrameIRError(
            "selected generic CALL branch condition is ambiguous"
        )

    guards = tuple(guard.condition for guard in rule.guards)
    if (
        not any(
            "py_recursion_remaining" in condition and "<= 1" in condition
            for condition in guards
        )
        or not any(
            "PEP523" in condition or "eval_frame" in condition
            for condition in guards
        )
        or any(
            "co_argcount" in condition and "oparg" in condition
            for condition in guards
        )
    ):
        raise CallGeneralFrameIRError("CALL general runtime guard changed")
    if bound and (
        not any("PyMethod_Type" in condition for condition in guards)
        or not any("PyStackRef_IsNull" in condition for condition in guards)
    ):
        raise CallGeneralFrameIRError(
            "bound general CALL normalization guards changed"
        )

    fast = _compact(rule.fast_action.body)
    if (
        not _contains_in_order(
            fast,
            (
                "int total_args = oparg",
                "if (!PyStackRef_IsNull(self_or_null))",
                "args--",
                "total_args++",
                "_PyEvalFramePushAndInit(tstate, callable, locals, "
                "args, total_args, NULL, frame)",
                "INPUTS_DEAD()",
                "SYNC_SP()",
                "if (temp == NULL)",
                "ERROR_NO_POP()",
            ),
        )
        or not _contains_in_order(
            fast,
            (
                "frame->return_offset=(uint16_t)(next_instr-this_instr)",
                "frame=tstate->current_frame=temp",
                "tstate->py_recursion_remaining--",
            ),
        )
    ):
        raise CallGeneralFrameIRError(
            "fast general CALL provider or outcome boundary changed"
        )

    provider = _unique_region(source_index, fast_entry.subject)
    provider_text = _compact(_span_text(
        root,
        provider.span.source_file,
        provider.span.start_line,
        provider.span.end_line,
        source_index,
    ))
    if not _contains_in_order(
        provider_text,
        (
            "_PyThreadState_PushFrame(tstate,code->co_framesize)",
            "if(frame==NULL)",
            "_PyFrame_Initialize",
            "initialize_locals",
            "returnNULL",
            "returnframe",
        ),
    ):
        raise CallGeneralFrameIRError(
            "shared general CALL provider outcome structure changed"
        )

    expansion_atoms: tuple[FrameSourceAtom, ...] = ()
    if bound:
        fast_expansion = _unique_region(
            source_index, "_EXPAND_METHOD", source_file="Python/bytecodes.c"
        )
        generic_expansion = _unique_region(
            source_index,
            "_MAYBE_EXPAND_METHOD",
            source_file="Python/bytecodes.c",
        )
        fast_expansion_text = _compact(_span_text(
            root,
            fast_expansion.span.source_file,
            fast_expansion.span.start_line,
            fast_expansion.span.end_line,
            source_index,
        ))
        generic_expansion_text = _compact(_span_text(
            root,
            generic_expansion.span.source_file,
            generic_expansion.span.start_line,
            generic_expansion.span.end_line,
            source_index,
        ))
        if not _contains_in_order(
            fast_expansion_text,
            (
                "assert(PyStackRef_IsNull(self_or_null))",
                "self_or_null=PyStackRef_FromPyObjectNew("
                "((PyMethodObject*)callable_o)->im_self)",
                "_PyStackRef temp=callable",
                "callable=PyStackRef_FromPyObjectNew("
                "((PyMethodObject*)callable_o)->im_func)",
                "PyStackRef_CLOSE(temp)",
            ),
        ) or not _contains_in_order(
            generic_expansion_text,
            (
                "PyStackRef_TYPE(callable)==&PyMethod_Type",
                "PyStackRef_IsNull(self_or_null)",
                "PyObject*self=((PyMethodObject*)callable_o)->im_self",
                "self_or_null=PyStackRef_FromPyObjectNew(self)",
                "PyObject*method=((PyMethodObject*)callable_o)->im_func",
                "_PyStackRef temp=callable",
                "callable=PyStackRef_FromPyObjectNew(method)",
                "PyStackRef_CLOSE(temp)",
            ),
        ):
            raise CallGeneralFrameIRError(
                "bound-method general CALL source expansions no longer agree"
            )
        expansion_atoms = (
            _atom_from_span(
                root,
                "fast-bound-method-expansion",
                fast_expansion.provenance_name,
                fast_expansion.span,
                source_index,
                semantic_hash=fast_expansion.semantic_hash,
            ),
            _atom_from_span(
                root,
                "generic-bound-method-expansion",
                generic_expansion.provenance_name,
                generic_expansion.span,
                source_index,
                semantic_hash=generic_expansion.semantic_hash,
            ),
        )

    function_kind = _unique_region(
        source_index, "function_kind", source_file="Python/specialize.c"
    )
    installer = _unique_region(
        source_index, "specialize_py_call", source_file="Python/specialize.c"
    )
    function_kind_text = _compact(_span_text(
        root,
        function_kind.span.source_file,
        function_kind.span.start_line,
        function_kind.span.end_line,
        source_index,
    ))
    installer_text = _compact(_span_text(
        root,
        installer.span.source_file,
        installer.span.start_line,
        installer.span.end_line,
        source_index,
    ))
    if (
        "returnSIMPLE_FUNCTION" not in function_kind_text
        or "argcount==nargs+bound_method" not in installer_text
        or "CALL_PY_GENERAL" not in installer_text
        or "CALL_BOUND_METHOD_GENERAL" not in installer_text
    ):
        raise CallGeneralFrameIRError(
            "installer general CALL route classification changed"
        )

    dispatch_span = _define_span(
        root, "Python/ceval_macros.h", "DISPATCH_INLINED", source_index
    )
    dispatch_text = _compact(_span_text(
        root,
        dispatch_span.source_file,
        dispatch_span.start_line,
        dispatch_span.end_line,
        source_index,
    ))
    if not _contains_in_order(
        dispatch_text,
        (
            "_PyFrame_SetStackPointer(frame,stack_pointer)",
            "frame=tstate->current_frame=(NEW_FRAME)",
            "JUMP_TO_LABEL(start_frame)",
        ),
    ):
        raise CallGeneralFrameIRError("generic inline dispatch changed")
    recursion_span = _last_function_span(
        root, "Python/ceval_macros.h", "_Py_EnterRecursivePy", source_index
    )
    recursion_text = _compact(_span_text(
        root,
        recursion_span.source_file,
        recursion_span.start_line,
        recursion_span.end_line,
        source_index,
    ))
    if (
        "tstate->py_recursion_remaining--<=0" not in recursion_text
        or "_Py_CheckRecursiveCallPy(tstate)" not in recursion_text
    ):
        raise CallGeneralFrameIRError("generic recursion entry changed")

    action_span = SourceSpan(
        action.span.source_file, action.span.start_line, action.span.end_line
    )
    generic_span = SourceSpan(
        generic_binding.selected_source_spans[0].source_file,
        min(span.start_line for span in generic_binding.selected_source_spans),
        max(span.end_line for span in generic_binding.selected_source_spans),
    )
    atoms = (
        _atom_from_span(
            root,
            "installer-parameter-classifier",
            function_kind.provenance_name,
            function_kind.span,
            source_index,
            semantic_hash=function_kind.semantic_hash,
        ),
        _atom_from_span(
            root,
            "installer-general-route",
            installer.provenance_name,
            installer.span,
            source_index,
            semantic_hash=installer.semantic_hash,
        ),
        _atom_from_span(
            root,
            "fast-general-frame-action",
            action.provenance_name,
            action_span,
            source_index,
            semantic_hash=action.semantic_hash,
        ),
        *expansion_atoms,
        _atom_from_span(
            root,
            "generic-selected-frame-branch",
            generic_region.provenance_name,
            generic_span,
            source_index,
            semantic_hash=generic_binding.source_effect_semantic_hash,
        ),
        _atom_from_span(
            root,
            "shared-checked-frame-provider",
            provider.provenance_name,
            provider.span,
            source_index,
            semantic_hash=provider.semantic_hash,
        ),
        _atom_from_span(
            root,
            "generic-inline-dispatch",
            "DISPATCH_INLINED",
            dispatch_span,
            source_index,
        ),
        _atom_from_span(
            root,
            "generic-recursion-entry",
            "_Py_EnterRecursivePy",
            recursion_span,
            source_index,
        ),
    )
    ir = CallGeneralFrameTransferIR(
        schema_version=CALL_GENERAL_FRAME_IR_SCHEMA_VERSION,
        grammar_id=CALL_GENERAL_FRAME_GRAMMAR_ID,
        opcode=rule.name,
        variant_id=component.variant_id,
        semantic_kind=component.semantic_kind,
        argument_projection=(
            "optional-self-prefix+ordered-positional-arguments"
        ),
        callable_projection=(
            "exact-bound-method.im_func" if bound else "input-callable"
        ),
        self_projection=(
            "exact-bound-method.im_self" if bound else "input-self-or-null"
        ),
        bound_method_normalization=(
            "specialized-and-generic-expansion-agree"
            if bound
            else "not-required"
        ),
        macro_stack_boundary=(
            "implicit-generated-stack-boundary"
            if implicit
            else "explicit-action-inputs"
        ),
        runtime_guard_profile=(
            *(("exact-bound-method", "null-self-sentinel") if bound else ()),
            "exact-python-function",
            "default-vectorcall-version-stable",
            "general-positional-arity",
            "recursion-remaining>1",
            "pep523-disabled",
        ),
        observable_fields=(
            "callable",
            "self-or-null",
            "ordered-positional-arguments",
            "total-argument-count",
            "provider-trace",
            "provider-temporaries",
            "provider-final-memory",
            "provider-returned-frame",
            "python-exception-state",
            "caller-stack-slots-after-provider",
            "return-offset-on-success",
            "recursion-after-success",
            "current-frame-on-success",
            "continuation-outcome",
        ),
        shared_provider_symbol=fast_entry.subject,
        provider_argument_alignment=(
            ("tstate", "tstate"),
            ("callable", "callable"),
            ("locals", "locals"),
            ("args", "arguments"),
            ("total_args", "total_args"),
            ("NULL", "NULL"),
            ("frame", "frame"),
        ),
        provider_observation_projection=(
            "same-provider-full-clight-execution-set"
        ),
        caller_stack_projection=(
            "inputs-dead+sync-sp-on-provider-return"
        ),
        success_projection=(
            "same-frame+return-offset+recursion-entry+continuation"
        ),
        failure_projection=(
            "same-provider-null+python-exception+error-no-pop"
        ),
        recursion_projection=(
            "direct-decrement=checked-entry-under-remaining>1"
        ),
        continuation_projection=(
            "same-opaque-continuation-after-shared-provider"
        ),
        fast_frame_entry_arguments=fast_entry.arguments,
        generic_frame_entry_arguments=generic_entry.arguments,
        generic_selected_branch_condition=branch_conditions[0],
        source_atoms=atoms,
        action_binding_semantic_sha256=(
            action_binding.source_effect_semantic_hash
        ),
        generic_binding_semantic_sha256=(
            generic_binding.source_effect_semantic_hash
        ),
        context_binding_semantic_sha256=(
            context_binding.source_effect_semantic_hash
        ),
        semantic_sha256="",
        binding_sha256="",
    ).with_identity()
    ir.validate()
    return ir
