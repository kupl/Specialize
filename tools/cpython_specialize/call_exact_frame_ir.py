from __future__ import annotations

"""Source-derived observation IR for exact Python CALL frame transfer.

The direct/bound exact-arity CALL specializations and the selected generic
``_DO_CALL`` branch use different C helpers.  This module does not assign
either helper a
handwritten Python meaning.  Instead it checks the source conditions which
make their observable frame transitions coincide and records only that
quotient:

* the installer selected an optimized function without complex parameters;
* the runtime guard establishes exact positional arity and stack space;
* both routes use the same callable, optional receiver and positional args;
* for a bound method, both source expansions select the same ``im_func`` and
  ``im_self`` fields before frame entry;
* the checked allocator therefore takes its existing-stack branch;
* ``initialize_locals`` therefore takes only its positional-copy branch; and
* return offset, caller-stack consumption, frame linkage and recursion entry
  normalize to the same values.

Concrete helper names are provenance.  Every semantic claim below is backed
by a content-addressed source span and extraction fails closed when one of
the required source transitions changes.
"""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import TYPE_CHECKING

from .call_frame_component_construction import (
    CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION,
    PythonFrameCallConstructionReport,
)
from .extractor import analyze_cpython
from .ir import SpecializationRule
from .source_effect_ir import (
    SourceEffect,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
    SourceSpan,
)

if TYPE_CHECKING:
    from .templates.evidence import ConstructionEvidence


CALL_EXACT_FRAME_IR_SCHEMA_VERSION = 3
CALL_EXACT_FRAME_GRAMMAR_ID = (
    "cpython.call.exact-frame.observable-transition.v1"
)


class CallExactFrameIRError(ValueError):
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
class FrameSourceAtom:
    role: str
    symbol: str
    source_file: str
    start_line: int
    end_line: int
    content_sha256: str
    region_semantic_sha256: str | None = None

    @property
    def semantic_payload(self) -> dict[str, object]:
        return {
            "role": self.role,
            "has_region_semantics": self.region_semantic_sha256 is not None,
            "region_semantic_sha256": self.region_semantic_sha256,
        }


@dataclass(frozen=True)
class CallExactFrameTransferIR:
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
    installer_parameter_profile: tuple[str, ...]
    runtime_guard_profile: tuple[str, ...]
    observable_fields: tuple[str, ...]
    frame_base_projection: str
    locals_projection: str
    caller_stack_projection: str
    return_offset_projection: str
    recursion_projection: str
    exception_projection: str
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
            "installer_parameter_profile": self.installer_parameter_profile,
            "runtime_guard_profile": self.runtime_guard_profile,
            "observable_fields": self.observable_fields,
            "frame_base_projection": self.frame_base_projection,
            "locals_projection": self.locals_projection,
            "caller_stack_projection": self.caller_stack_projection,
            "return_offset_projection": self.return_offset_projection,
            "recursion_projection": self.recursion_projection,
            "exception_projection": self.exception_projection,
            "continuation_projection": self.continuation_projection,
            "fast_frame_entry_arity": len(self.fast_frame_entry_arguments),
            "generic_frame_entry_arity": len(
                self.generic_frame_entry_arguments
            ),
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

    def with_identity(self) -> "CallExactFrameTransferIR":
        semantic = _digest(self.semantic_payload())
        provisional = replace(self, semantic_sha256=semantic)
        return replace(
            provisional,
            binding_sha256=_digest(provisional.binding_payload()),
        )

    def validate(self) -> None:
        required_roles = {
            "installer-parameter-classifier",
            "installer-exact-route",
            "fast-exact-frame-action",
            "generic-selected-frame-branch",
            "fast-unchecked-frame-provider",
            "generic-checked-frame-provider",
            "generic-local-initializer",
            "common-frame-initializer",
            "checked-stack-allocator",
            "generic-inline-dispatch",
            "generic-recursion-entry",
        }
        variant_projection = {
            "direct-exact": (
                "direct-exact-frame",
                "input-callable",
                "input-self-or-null",
                "not-required",
                "explicit-action-inputs",
                (),
            ),
            "bound-exact": (
                "bound-exact-frame",
                "exact-bound-method.im_func",
                "exact-bound-method.im_self",
                "specialized-and-generic-expansion-agree",
                "explicit-action-inputs",
                (
                    "fast-bound-method-expansion",
                    "generic-bound-method-expansion",
                ),
            ),
            "direct-exact-implicit-stack": (
                "direct-exact-frame",
                "input-callable",
                "input-self-or-null",
                "not-required",
                "implicit-generated-stack-boundary",
                (),
            ),
            "bound-exact-implicit-stack": (
                "bound-exact-frame",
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
            (
                "exact-bound-method",
                "null-self-sentinel",
            )
            if self.variant_id.startswith("bound-exact")
            else ()
        ) + (
            "exact-python-function",
            "default-vectorcall-version-stable",
            "exact-positional-arity",
            "existing-frame-stack-space",
            "recursion-remaining>1",
            "pep523-disabled",
        )
        if (
            self.schema_version != CALL_EXACT_FRAME_IR_SCHEMA_VERSION
            or self.grammar_id != CALL_EXACT_FRAME_GRAMMAR_ID
            or not self.opcode
            or variant_projection is None
            or self.semantic_kind != variant_projection[0]
            or self.argument_projection
            != "optional-self-prefix+ordered-positional-arguments"
            or self.callable_projection != variant_projection[1]
            or self.self_projection != variant_projection[2]
            or self.bound_method_normalization != variant_projection[3]
            or self.macro_stack_boundary != variant_projection[4]
            or self.installer_parameter_profile
            != (
                "optimized-locals",
                "no-varargs",
                "no-varkeywords",
                "no-keyword-only-parameters",
            )
            or self.runtime_guard_profile != expected_guard_profile
            or self.observable_fields
            != (
                "callable",
                "self-or-null",
                "ordered-positional-arguments",
                "argument-count",
                "frame-base",
                "previous-frame",
                "caller-stack-slots-after-entry",
                "return-offset",
                "recursion-after-entry",
                "current-frame",
                "exception",
                "continuation-outcome",
            )
            or self.frame_base_projection
            != "current-datastack-top-under-stack-space-guard"
            or self.locals_projection
            != "self-when-present-then-positional-arguments"
            or self.caller_stack_projection != "consume-oparg+2-slots"
            or self.return_offset_projection != "instruction-size"
            or self.recursion_projection
            != "direct-decrement=checked-entry-under-remaining>1"
            or self.exception_projection
            != "no-pre-continuation-exception-under-exact-guards"
            or self.continuation_projection != "same-initialized-frame"
            or len(self.fast_frame_entry_arguments) != 4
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
            raise CallExactFrameIRError(
                "CALL exact-frame IR is incomplete or inconsistent"
            )


def _source_path(
    root: Path,
    source_file: str,
    source_index: SourceEffectIndex,
) -> Path:
    override = dict(source_index.source_override_paths).get(source_file)
    return Path(override) if override is not None else root / source_file


def _span_text(
    root: Path,
    source_file: str,
    start_line: int,
    end_line: int,
    source_index: SourceEffectIndex,
) -> str:
    lines = _source_path(root, source_file, source_index).read_text(
        errors="surrogateescape"
    ).splitlines(keepends=True)
    if start_line <= 0 or end_line < start_line or end_line > len(lines):
        raise CallExactFrameIRError(
            f"invalid source span: {source_file}:{start_line}-{end_line}"
        )
    return "".join(lines[start_line - 1:end_line])


def _atom_from_span(
    root: Path,
    role: str,
    symbol: str,
    span: SourceSpan,
    source_index: SourceEffectIndex,
    *,
    semantic_hash: str | None = None,
) -> FrameSourceAtom:
    text = _span_text(
        root,
        span.source_file,
        span.start_line,
        span.end_line,
        source_index,
    )
    return FrameSourceAtom(
        role=role,
        symbol=symbol,
        source_file=span.source_file,
        start_line=span.start_line,
        end_line=span.end_line,
        content_sha256=sha256(text.encode()).hexdigest(),
        region_semantic_sha256=semantic_hash,
    )


def _compact(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"//[^\n]*", "", text)
    return re.sub(r"\s+", "", text)


def _contains_in_order(text: str, fragments: tuple[str, ...]) -> bool:
    offset = 0
    for fragment in fragments:
        found = text.find(_compact(fragment), offset)
        if found < 0:
            return False
        offset = found + len(_compact(fragment))
    return True


def _binding(
    report: PythonFrameCallConstructionReport,
    capability: str,
) -> SourceEvidenceBinding:
    matches = tuple(
        item
        for item in report.source_effect_bindings
        if item.capability == capability
    )
    if len(matches) != 1:
        raise CallExactFrameIRError(
            f"source capability is missing or ambiguous: {capability}"
        )
    return matches[0]


def _unique_region(
    source_index: SourceEffectIndex,
    symbol: str,
    *,
    source_file: str | None = None,
) -> SourceEffectRegion:
    matches = tuple(
        region
        for region in source_index.regions
        if region.provenance_name == symbol
        and (source_file is None or region.span.source_file == source_file)
    )
    if len(matches) != 1:
        raise CallExactFrameIRError(
            f"source helper is missing or ambiguous: {symbol} ({len(matches)})"
        )
    return matches[0]


def _last_function_span(
    root: Path,
    source_file: str,
    symbol: str,
    source_index: SourceEffectIndex,
) -> SourceSpan:
    """Find a C function body when the SourceEffect parser skips its ABI."""

    source = _source_path(root, source_file, source_index).read_text(
        errors="surrogateescape"
    )
    matches = tuple(
        re.finditer(
            rf"^[ \t]*(?:[A-Za-z_][A-Za-z0-9_]*[ \t*]+)*"
            rf"\b{re.escape(symbol)}\s*\([^;{{}}]*\)\s*{{",
            source,
            re.MULTILINE,
        )
    )
    if not matches:
        raise CallExactFrameIRError(f"required C helper is missing: {symbol}")
    match = matches[-1]
    open_brace = source.find("{", match.start(), match.end())
    depth = 0
    index = open_brace
    state = "code"
    while index < len(source):
        char = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if state == "code":
            if char == "/" and following == "*":
                state = "comment"
                index += 2
                continue
            if char == "/" and following == "/":
                state = "line-comment"
                index += 2
                continue
            if char == '"':
                state = "string"
            elif char == "'":
                state = "character"
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    start_line = source.count("\n", 0, match.start()) + 1
                    end_line = source.count("\n", 0, index) + 1
                    return SourceSpan(source_file, start_line, end_line)
        elif state == "comment" and char == "*" and following == "/":
            state = "code"
            index += 2
            continue
        elif state == "line-comment" and char == "\n":
            state = "code"
        elif state in {"string", "character"}:
            if char == "\\":
                index += 2
                continue
            if (state == "string" and char == '"') or (
                state == "character" and char == "'"
            ):
                state = "code"
        index += 1
    raise CallExactFrameIRError(f"unterminated C helper: {symbol}")


def _define_span(
    root: Path,
    source_file: str,
    symbol: str,
    source_index: SourceEffectIndex,
) -> SourceSpan:
    lines = _source_path(root, source_file, source_index).read_text(
        errors="surrogateescape"
    ).splitlines()
    starts = tuple(
        index
        for index, line in enumerate(lines)
        if re.match(rf"\s*#define\s+{re.escape(symbol)}(?:\s|\()", line)
    )
    if not starts:
        raise CallExactFrameIRError(f"required C macro is missing: {symbol}")
    start = starts[-1]
    end = start
    while lines[end].rstrip().endswith("\\"):
        end += 1
        if end >= len(lines):
            raise CallExactFrameIRError(
                f"unterminated C macro: {symbol}"
            )
    return SourceSpan(source_file, start + 1, end + 1)


def _call_effect(
    regions: tuple[SourceEffectRegion, ...],
    contract: str,
) -> tuple[SourceEffectRegion, SourceEffect]:
    matches = tuple(
        (region, effect)
        for region in regions
        for effect in region.effects
        if effect.kind == "call" and effect.atomic_contract_id == contract
    )
    if len(matches) != 1:
        raise CallExactFrameIRError(
            f"expected one {contract} call, got {len(matches)}"
        )
    return matches[0]


def derive_call_exact_frame_ir(
    cpython_root: Path,
    rule: SpecializationRule,
    report: PythonFrameCallConstructionReport,
    construction_evidence: "ConstructionEvidence",
    *,
    source_index: SourceEffectIndex | None = None,
) -> CallExactFrameTransferIR:
    """Derive the exact CALL frame quotient from selected CPython C source."""

    root = cpython_root.resolve()
    if (
        report.schema_version != CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION
        or (report.cpython_version, report.commit)
        != (rule.source.cpython_version, rule.source.commit)
        or construction_evidence.evidence_kind
        != "python-function-version-frame-entry"
        or construction_evidence.variant_id
        not in {
            "direct-exact",
            "bound-exact",
            "direct-exact-implicit-stack",
            "bound-exact-implicit-stack",
        }
        or rule.family != "CALL"
        or rule.deopt.target != "CALL"
    ):
        raise CallExactFrameIRError(
            "CALL exact-frame inputs do not describe one exact route"
        )
    matches = tuple(item for item in report.rules if item.target == rule.name)
    if len(matches) != 1:
        raise CallExactFrameIRError(
            f"CALL exact-frame component is ambiguous for {rule.name}"
        )
    component = matches[0]
    expected_semantic_kind = (
        "bound-exact-frame"
        if construction_evidence.variant_id.startswith("bound-exact")
        else "direct-exact-frame"
    )
    if (
        component.semantic_kind != expected_semantic_kind
        or component.variant_id != construction_evidence.variant_id
        or "unchecked-exact-argument-frame-transfer"
        not in component.execution_protocol
    ):
        raise CallExactFrameIRError("CALL route is not direct exact frame entry")

    if source_index is None:
        session = analyze_cpython(root)
        source_index = SourceEffectIndex.build_all(
            root, session.analyzer.lexer
        )

    action_binding = _binding(report, component.action_binding_capability)
    generic_binding = _binding(report, component.generic_binding_capability)
    context_binding = _binding(report, component.context_binding_capability)
    if not generic_binding.selected_source_spans:
        raise CallExactFrameIRError(
            "generic exact CALL binding has no selected source slice"
        )

    action, action_regions, _action_edges = source_index.action_graph(
        rule.name, max_call_depth=3
    )
    generic_regions = tuple(
        region
        for region in source_index.regions
        if region.provenance_name == "_DO_CALL"
        and region.span.source_file == generic_binding.source_spans[0].source_file
    )
    if len(generic_regions) != 1:
        raise CallExactFrameIRError("generic CALL action is ambiguous")
    generic_region = generic_regions[0]

    _fast_owner, fast_entry = _call_effect(action_regions, "frame-entry")
    selected_lines = {
        line
        for span in generic_binding.selected_source_spans
        for line in range(span.start_line, span.end_line + 1)
    }
    generic_entries = tuple(
        effect
        for effect in generic_region.effects
        if effect.kind == "call"
        and effect.atomic_contract_id == "frame-entry"
        and effect.source_line in selected_lines
    )
    if len(generic_entries) != 1:
        raise CallExactFrameIRError(
            "selected generic CALL frame provider is missing or ambiguous"
        )
    generic_entry = generic_entries[0]
    if len(fast_entry.arguments) != 4 or len(generic_entry.arguments) != 7:
        raise CallExactFrameIRError("CALL frame provider ABI changed")

    guard_conditions = tuple(guard.condition for guard in rule.guards)
    if (
        not any("co_argcount" in item and "oparg" in item
                for item in guard_conditions)
        or not any("HasStackSpace" in item for item in guard_conditions)
        or not any("py_recursion_remaining" in item and "<= 1" in item
                   for item in guard_conditions)
        or not any(
            "PEP523" in item or "eval_frame" in item
            for item in guard_conditions
        )
    ):
        raise CallExactFrameIRError("CALL exact runtime guard profile changed")
    bound_exact = component.variant_id.startswith("bound-exact")
    implicit_stack = component.variant_id.endswith("-implicit-stack")
    if bound_exact and (
        not any(
            "PyMethod_Type" in item and "!=" in item
            for item in guard_conditions
        )
        or not any(
            "PyStackRef_IsNull" in item and "null" in item
            for item in guard_conditions
        )
    ):
        raise CallExactFrameIRError(
            "bound exact CALL normalization guards changed"
        )

    fast_compact = _compact(rule.fast_action.body)
    frame_transition = (
        (
            "new_frame=_PyFrame_PushUnchecked("
            "tstate,callable,oparg+has_self,frame)",
            "new_frame->localsplus[0]=self_or_null",
            "for(int i=0;i<oparg;i++)",
            "first_non_self_local[i]=args[i]",
            "frame->return_offset=(uint16_t)(next_instr-this_instr)",
            "_PyInterpreterFrame*temp=new_frame",
            "frame=tstate->current_frame=temp",
            "tstate->py_recursion_remaining--",
        )
        if implicit_stack
        else (
            "_PyFrame_PushUnchecked(tstate,callable,oparg+has_self,frame)",
            "pushed_frame->localsplus[0]=self_or_null",
            "for(int i=0;i<oparg;i++)",
            "first_non_self_local[i]=args[i]",
            "frame->return_offset=(uint16_t)(next_instr-this_instr)",
            "frame=tstate->current_frame=temp",
            "tstate->py_recursion_remaining--",
        )
    )
    if not _contains_in_order(fast_compact, frame_transition):
        raise CallExactFrameIRError("fast exact CALL frame transition changed")

    selected_effects = tuple(
        effect
        for effect in generic_region.effects
        if effect.source_line in selected_lines
    )

    def selected_one(predicate: object) -> SourceEffect:
        assert callable(predicate)
        found = tuple(effect for effect in selected_effects if predicate(effect))
        if len(found) != 1:
            raise CallExactFrameIRError(
                "selected generic exact CALL transition changed"
            )
        return found[0]

    total_init = selected_one(
        lambda effect: effect.kind == "write"
        and effect.subject.strip() == "total_args"
        and effect.value.replace(" ", "") == "=oparg"
    )
    argument_init = selected_one(
        lambda effect: effect.kind == "write"
        and effect.subject.strip() == "arguments"
        and effect.value.replace(" ", "") == "=args"
    )
    self_branch = selected_one(
        lambda effect: effect.kind == "branch"
        and "PyStackRef_IsNull" in effect.value
        and "self_or_null" in effect.value
    )
    argument_shift = selected_one(
        lambda effect: effect.kind == "write"
        and effect.subject.strip() == "arguments"
        and effect.value.strip() == "--"
    )
    total_increment = selected_one(
        lambda effect: effect.kind == "write"
        and effect.subject.strip() == "total_args"
        and effect.value.strip() == "++"
    )
    null_branch = selected_one(
        lambda effect: effect.kind == "branch"
        and "new_frame" in effect.value
        and "NULL" in effect.value
    )
    error_exit = selected_one(
        lambda effect: effect.kind == "call"
        and effect.atomic_contract_id == "exception-boundary"
        and effect.source_line == null_branch.source_line + 1
    )
    return_write = selected_one(
        lambda effect: effect.kind == "write"
        and "return_offset" in effect.subject
        and "INSTRUCTION_SIZE" in effect.value
    )
    dispatch = selected_one(
        lambda effect: effect.kind == "call"
        and effect.atomic_contract_id == "checked-frame-dispatch"
    )
    ordered_generic_effects = (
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
    if tuple(effect.ordinal for effect in ordered_generic_effects) != tuple(
        sorted(effect.ordinal for effect in ordered_generic_effects)
    ):
        raise CallExactFrameIRError(
            "selected generic exact CALL transition changed"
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
        raise CallExactFrameIRError(
            "selected generic CALL branch condition is ambiguous"
        )

    function_kind = _unique_region(
        source_index, "function_kind", source_file="Python/specialize.c"
    )
    installer = _unique_region(
        source_index, "specialize_py_call", source_file="Python/specialize.c"
    )
    generic_provider = _unique_region(source_index, generic_entry.subject)
    local_initializer_calls = tuple(
        effect.subject
        for effect in generic_provider.effects
        if effect.kind == "call"
        and len(effect.arguments) >= 5
        and any("localsplus" in argument for argument in effect.arguments)
        and any("argcount" in argument for argument in effect.arguments)
    )
    if len(set(local_initializer_calls)) != 1:
        raise CallExactFrameIRError(
            "generic CALL local initializer is missing or ambiguous"
        )
    local_initializer = _unique_region(
        source_index, local_initializer_calls[0]
    )
    unchecked_provider = _unique_region(source_index, fast_entry.subject)
    frame_initializers = tuple(
        effect.subject
        for region in (generic_provider, unchecked_provider)
        for effect in region.effects
        if effect.kind == "call"
        and any("previous" in argument for argument in effect.arguments)
        and any("code" in argument for argument in effect.arguments)
        and any("frame" in argument for argument in effect.arguments)
    )
    common_initializers = tuple(sorted(set(frame_initializers)))
    if len(common_initializers) != 1:
        raise CallExactFrameIRError(
            "fast/generic CALL no longer share one frame initializer"
        )
    frame_initializer = _unique_region(
        source_index, common_initializers[0]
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
    provider_text = _compact(_span_text(
        root,
        generic_provider.span.source_file,
        generic_provider.span.start_line,
        generic_provider.span.end_line,
        source_index,
    ))
    locals_text = _compact(_span_text(
        root,
        local_initializer.span.source_file,
        local_initializer.span.start_line,
        local_initializer.span.end_line,
        source_index,
    ))
    unchecked_text = _compact(_span_text(
        root,
        unchecked_provider.span.source_file,
        unchecked_provider.span.start_line,
        unchecked_provider.span.end_line,
        source_index,
    ))
    initializer_text = _compact(_span_text(
        root,
        frame_initializer.span.source_file,
        frame_initializer.span.start_line,
        frame_initializer.span.end_line,
        source_index,
    ))
    if not all((
        "CO_VARKEYWORDS|CO_VARARGS" in function_kind_text,
        "co_kwonlyargcount" in function_kind_text,
        "CO_OPTIMIZED" in function_kind_text,
        "returnSIMPLE_FUNCTION" in function_kind_text,
        "kind=function_kind(code)" in installer_text,
        "func->vectorcall!=_PyFunction_Vectorcall" in installer_text,
        "argcount=code->co_argcount" in installer_text,
        "argcount==nargs+bound_method" in installer_text,
        "_PyThreadState_PushFrame(tstate,code->co_framesize)"
        in provider_text,
        "_PyFrame_Initialize" in provider_text,
        f"{local_initializer.provenance_name}" in provider_text,
        "localsplus[j]=args[j]" in locals_text,
        "if(kwnames!=NULL)" in locals_text,
        "if(argcount<co->co_argcount)" in locals_text,
        "co_kwonlyargcount>0" in locals_text,
        "new_frame=(_PyInterpreterFrame*)tstate->datastack_top"
        in unchecked_text,
        "tstate->datastack_top+=code->co_framesize" in unchecked_text,
        "frame->previous=previous" in initializer_text,
        "frame->f_funcobj=func" in initializer_text,
        "frame->f_locals=locals" in initializer_text,
    )):
        raise CallExactFrameIRError(
            "exact CALL helper source no longer normalizes structurally"
        )

    expansion_atoms: tuple[FrameSourceAtom, ...] = ()
    if bound_exact:
        fast_expansion = _unique_region(
            source_index,
            "_INIT_CALL_BOUND_METHOD_EXACT_ARGS",
            source_file="Python/bytecodes.c",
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
        common_expansion = (
            "self_or_null=PyStackRef_FromPyObjectNew("
            "((PyMethodObject*)callable_o)->im_self)",
            "_PyStackReftemp=callable",
            "callable=PyStackRef_FromPyObjectNew("
            "((PyMethodObject*)callable_o)->im_func)",
            "PyStackRef_CLOSE(temp)",
        )
        if (
            not _contains_in_order(
                fast_expansion_text,
                (
                    "assert(PyStackRef_IsNull(self_or_null))",
                    "PyObject*callable_o="
                    "PyStackRef_AsPyObjectBorrow(callable)",
                    *common_expansion,
                ),
            )
            or not _contains_in_order(
                generic_expansion_text,
                (
                    "PyStackRef_TYPE(callable)==&PyMethod_Type",
                    "PyStackRef_IsNull(self_or_null)",
                    "PyObject*callable_o="
                    "PyStackRef_AsPyObjectBorrow(callable)",
                    "PyObject*self=((PyMethodObject*)callable_o)->im_self",
                    "self_or_null=PyStackRef_FromPyObjectNew(self)",
                    "PyObject*method=((PyMethodObject*)callable_o)->im_func",
                    "_PyStackReftemp=callable",
                    "callable=PyStackRef_FromPyObjectNew(method)",
                    "PyStackRef_CLOSE(temp)",
                ),
            )
        ):
            raise CallExactFrameIRError(
                "bound-method CALL source expansions no longer agree"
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

    allocator_symbol = next(
        effect.subject
        for effect in generic_provider.effects
        if effect.kind == "call"
        and any("co_framesize" in argument for argument in effect.arguments)
        and len(effect.arguments) == 2
    )
    allocator_span = _last_function_span(
        root, "Python/pystate.c", allocator_symbol, source_index
    )
    allocator_text = _compact(_span_text(
        root,
        allocator_span.source_file,
        allocator_span.start_line,
        allocator_span.end_line,
        source_index,
    ))
    if not _contains_in_order(
        allocator_text,
        (
            "if(_PyThreadState_HasStackSpace(tstate,(int)size))",
            "res=(_PyInterpreterFrame*)tstate->datastack_top",
            "tstate->datastack_top+=size",
            "return res",
        ),
    ):
        raise CallExactFrameIRError(
            "checked CALL allocator existing-stack branch changed"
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
        raise CallExactFrameIRError("generic inline dispatch changed")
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
        raise CallExactFrameIRError("generic recursion entry changed")

    action_atom_span = SourceSpan(
        action.span.source_file,
        action.span.start_line,
        action.span.end_line,
    )
    generic_selected_span = SourceSpan(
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
            "installer-exact-route",
            installer.provenance_name,
            installer.span,
            source_index,
            semantic_hash=installer.semantic_hash,
        ),
        _atom_from_span(
            root,
            "fast-exact-frame-action",
            action.provenance_name,
            action_atom_span,
            source_index,
            semantic_hash=action.semantic_hash,
        ),
        *expansion_atoms,
        _atom_from_span(
            root,
            "generic-selected-frame-branch",
            generic_region.provenance_name,
            generic_selected_span,
            source_index,
            semantic_hash=generic_binding.source_effect_semantic_hash,
        ),
        _atom_from_span(
            root,
            "fast-unchecked-frame-provider",
            unchecked_provider.provenance_name,
            unchecked_provider.span,
            source_index,
            semantic_hash=unchecked_provider.semantic_hash,
        ),
        _atom_from_span(
            root,
            "generic-checked-frame-provider",
            generic_provider.provenance_name,
            generic_provider.span,
            source_index,
            semantic_hash=generic_provider.semantic_hash,
        ),
        _atom_from_span(
            root,
            "generic-local-initializer",
            local_initializer.provenance_name,
            local_initializer.span,
            source_index,
            semantic_hash=local_initializer.semantic_hash,
        ),
        _atom_from_span(
            root,
            "common-frame-initializer",
            frame_initializer.provenance_name,
            frame_initializer.span,
            source_index,
            semantic_hash=frame_initializer.semantic_hash,
        ),
        _atom_from_span(
            root,
            "checked-stack-allocator",
            allocator_symbol,
            allocator_span,
            source_index,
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
    ir = CallExactFrameTransferIR(
        schema_version=CALL_EXACT_FRAME_IR_SCHEMA_VERSION,
        grammar_id=CALL_EXACT_FRAME_GRAMMAR_ID,
        opcode=rule.name,
        variant_id=component.variant_id,
        semantic_kind=component.semantic_kind,
        argument_projection=(
            "optional-self-prefix+ordered-positional-arguments"
        ),
        callable_projection=(
            "exact-bound-method.im_func"
            if bound_exact
            else "input-callable"
        ),
        self_projection=(
            "exact-bound-method.im_self"
            if bound_exact
            else "input-self-or-null"
        ),
        bound_method_normalization=(
            "specialized-and-generic-expansion-agree"
            if bound_exact
            else "not-required"
        ),
        macro_stack_boundary=(
            "implicit-generated-stack-boundary"
            if implicit_stack
            else "explicit-action-inputs"
        ),
        installer_parameter_profile=(
            "optimized-locals",
            "no-varargs",
            "no-varkeywords",
            "no-keyword-only-parameters",
        ),
        runtime_guard_profile=(
            *(
                ("exact-bound-method", "null-self-sentinel")
                if bound_exact
                else ()
            ),
            "exact-python-function",
            "default-vectorcall-version-stable",
            "exact-positional-arity",
            "existing-frame-stack-space",
            "recursion-remaining>1",
            "pep523-disabled",
        ),
        observable_fields=(
            "callable",
            "self-or-null",
            "ordered-positional-arguments",
            "argument-count",
            "frame-base",
            "previous-frame",
            "caller-stack-slots-after-entry",
            "return-offset",
            "recursion-after-entry",
            "current-frame",
            "exception",
            "continuation-outcome",
        ),
        frame_base_projection=(
            "current-datastack-top-under-stack-space-guard"
        ),
        locals_projection=(
            "self-when-present-then-positional-arguments"
        ),
        caller_stack_projection="consume-oparg+2-slots",
        return_offset_projection="instruction-size",
        recursion_projection=(
            "direct-decrement=checked-entry-under-remaining>1"
        ),
        exception_projection=(
            "no-pre-continuation-exception-under-exact-guards"
        ),
        continuation_projection="same-initialized-frame",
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
