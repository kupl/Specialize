"""Typed lowering of guard-selected unary observations.

This module does not choose an opcode, family, helper, or proof schema.  It
accepts an already extracted ``RuleIR`` and guard-directed ``GenericPathIR``
and recognizes a small C/bytecode-DSL observation grammar.  A successful
lowering means that the fast and selected-generic source slices independently
normalize to the same unary Boolean observation.  Generic behavior outside
the extracted guard is not an input.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Iterable

from .generic_path_ir import GenericPathIR
from .ir import SpecializationRule, UopPart


GUARDED_UNARY_OBSERVATION_IR_SCHEMA_VERSION = 5
GUARDED_UNARY_OBSERVATION_GRAMMAR_ID = (
    "guarded-unary-observation.boolean-term.v5"
)


class GuardedObservationLoweringError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        required_invariant: "RequiredRepresentationInvariant | None" = None,
    ) -> None:
        super().__init__(message)
        self.required_invariant = required_invariant


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


def _normalize(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"//[^\n]*", "", text)
    return re.sub(r"\s+", "", text)


@dataclass(frozen=True)
class UnaryBooleanObservationTerm:
    """One name-independent unary Boolean observation term."""

    kind: str
    constant_value: bool | None = None
    predicate_polarity: str | None = None
    projection_domain: str | None = None
    input_role: str = "stack-top"
    primitive_body_sha256: str | None = None
    provenance_primitive: str | None = None
    semantic_sha256: str = ""

    def with_identity(self) -> "UnaryBooleanObservationTerm":
        payload = {
            "kind": self.kind,
            "constant_value": self.constant_value,
            "predicate_polarity": self.predicate_polarity,
            "projection_domain": self.projection_domain,
            "input_role": self.input_role,
            # The source spelling is provenance.  The content-addressed body
            # identifies the opaque predicate used by both routes.
            "primitive_body_sha256": self.primitive_body_sha256,
        }
        return replace(self, semantic_sha256=_digest(payload))

    def validate(self) -> None:
        if self.kind == "constant-bool":
            valid = (
                isinstance(self.constant_value, bool)
                and self.predicate_polarity is None
                and self.projection_domain is None
                and self.primitive_body_sha256 is None
                and self.provenance_primitive is None
            )
        elif self.kind == "opaque-predicate-bool":
            valid = (
                self.constant_value is None
                and self.predicate_polarity in {"identity", "negated"}
                and self.projection_domain is None
                and self.primitive_body_sha256 is not None
                and re.fullmatch(
                    r"[0-9a-f]{64}", self.primitive_body_sha256
                )
                is not None
                and bool(self.provenance_primitive)
            )
        elif self.kind == "guard-domain-bool-projection":
            valid = (
                self.constant_value is None
                and self.predicate_polarity is None
                and self.projection_domain == "exact-bool"
                and self.primitive_body_sha256 is None
                and self.provenance_primitive is None
            )
        elif self.kind == "natural-measure-bool":
            valid = (
                self.constant_value is None
                and self.predicate_polarity is None
                and bool(self.projection_domain)
                and self.primitive_body_sha256 is None
                and self.provenance_primitive is None
            )
        elif self.kind == "singleton-measure-bool":
            valid = (
                self.constant_value is None
                and self.predicate_polarity is None
                and bool(self.projection_domain)
                and self.primitive_body_sha256 is None
                and self.provenance_primitive is None
            )
        else:
            valid = False
        if (
            not valid
            or self.input_role != "stack-top"
            or self.semantic_sha256 != self.with_identity().semantic_sha256
        ):
            raise GuardedObservationLoweringError(
                "invalid guarded unary observation term"
            )


@dataclass(frozen=True)
class RequiredRepresentationInvariant:
    """One source-shaped fact still needed to equate two observations."""

    kind: str
    guard_domain: str
    fast_source_term: str
    generic_source_term: str
    selected_source_bindings: tuple[
        tuple[str, str, int, int, str], ...
    ]
    semantic_sha256: str
    binding_sha256: str

    def validate(self) -> None:
        semantic = _digest({
            "kind": self.kind,
            "guard_domain": self.guard_domain,
        })
        binding = _digest({
            "semantic": semantic,
            "fast": self.fast_source_term,
            "generic": self.generic_source_term,
            "sources": self.selected_source_bindings,
        })
        if (
            self.kind not in {
                "measure-nonnegative",
                "singleton-iff-zero-measure",
            }
            or not self.guard_domain
            or not self.fast_source_term
            or not self.generic_source_term
            or not self.selected_source_bindings
            or self.semantic_sha256 != semantic
            or self.binding_sha256 != binding
        ):
            raise GuardedObservationLoweringError(
                "invalid representation-invariant obligation"
            )


@dataclass(frozen=True)
class GuardedUnaryObservationIR:
    schema_version: int
    grammar_id: str
    provenance_rule: str
    operation: str
    guard_domain: str
    input_count: int
    output_count: int
    fast_term: UnaryBooleanObservationTerm
    generic_term: UnaryBooleanObservationTerm
    canonical_term: UnaryBooleanObservationTerm
    representation_invariant: RequiredRepresentationInvariant | None
    primitive_source_binding: tuple[str, str, int, int, str] | None
    fast_source_bindings: tuple[tuple[str, int, str], ...]
    guard_source_bindings: tuple[tuple[str, int, str, str], ...]
    context_frontier_bindings: tuple[
        tuple[str, str, str, str], ...
    ]
    installer_source_binding: tuple[str, str, int, int, str]
    selected_source_bindings: tuple[
        tuple[str, str, int, int, str], ...
    ]
    macro_effect_semantic_sha256: str
    macro_effect_source_witness_sha256: str
    generic_path_semantic_sha256: str
    generic_path_binding_sha256: str
    semantic_sha256: str
    binding_sha256: str

    def identity_payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "grammar_id": self.grammar_id,
            "operation": self.operation,
            "guard_domain": self.guard_domain,
            "input_count": self.input_count,
            "output_count": self.output_count,
            "fast_term": self.fast_term.semantic_sha256,
            "generic_term": self.generic_term.semantic_sha256,
            "canonical_term": self.canonical_term.semantic_sha256,
            "representation_invariant": (
                None
                if self.representation_invariant is None
                else self.representation_invariant.semantic_sha256
            ),
            "context_frontier": tuple(
                item[3] for item in self.context_frontier_bindings
            ),
            "macro_effect": self.macro_effect_semantic_sha256,
            "generic_path": self.generic_path_semantic_sha256,
        }

    def expected_semantic_sha256(self) -> str:
        return _digest(self.identity_payload())

    def expected_binding_sha256(self) -> str:
        return _digest({
            "semantic": self.expected_semantic_sha256(),
            "primitive": self.primitive_source_binding,
            "fast-sources": self.fast_source_bindings,
            "representation_invariant": (
                None
                if self.representation_invariant is None
                else self.representation_invariant.binding_sha256
            ),
            "guards": self.guard_source_bindings,
            "context-frontier": self.context_frontier_bindings,
            "installer": self.installer_source_binding,
            "sources": self.selected_source_bindings,
            "macro-source": self.macro_effect_source_witness_sha256,
            "generic-binding": self.generic_path_binding_sha256,
        })

    def validate(self) -> None:
        self.fast_term.validate()
        self.generic_term.validate()
        self.canonical_term.validate()
        if self.representation_invariant is not None:
            self.representation_invariant.validate()
        representation_valid = (
            self.canonical_term.kind == "natural-measure-bool"
            and self.representation_invariant is not None
            and self.representation_invariant.kind == "measure-nonnegative"
            and self.representation_invariant.guard_domain
            == self.guard_domain
            and self.canonical_term.projection_domain == self.guard_domain
        ) or (
            self.canonical_term.kind == "singleton-measure-bool"
            and self.representation_invariant is not None
            and self.representation_invariant.kind
            == "singleton-iff-zero-measure"
            and self.representation_invariant.guard_domain
            == self.guard_domain
            and self.canonical_term.projection_domain == self.guard_domain
        ) or (
            self.canonical_term.kind not in {
                "natural-measure-bool",
                "singleton-measure-bool",
            }
            and self.representation_invariant is None
        )
        hashes: Iterable[str] = (
            self.macro_effect_semantic_sha256,
            self.macro_effect_source_witness_sha256,
            self.generic_path_semantic_sha256,
            self.generic_path_binding_sha256,
            self.semantic_sha256,
            self.binding_sha256,
        )
        fast_sources_valid = all(
            bool(name)
            and line >= 1
            and re.fullmatch(r"[0-9a-f]{64}", content_hash) is not None
            for name, line, content_hash in self.fast_source_bindings
        )
        frontier_valid = all(
            bool(kind)
            and bool(contract_id)
            and resolution in {
                "reviewed-primitive-contract",
                "compcert-derived-contract",
            }
            and re.fullmatch(r"[0-9a-f]{64}", semantic_hash) is not None
            for kind, contract_id, resolution, semantic_hash
            in self.context_frontier_bindings
        )
        installer_valid = (
            bool(self.installer_source_binding[0])
            and self.installer_source_binding[1]
            == "Python/specialize.c"
            and self.installer_source_binding[2] >= 1
            and self.installer_source_binding[3]
            >= self.installer_source_binding[2]
            and re.fullmatch(
                r"[0-9a-f]{64}", self.installer_source_binding[4]
            )
            is not None
            and self.installer_source_binding
            in self.selected_source_bindings
        )
        if (
            self.schema_version
            != GUARDED_UNARY_OBSERVATION_IR_SCHEMA_VERSION
            or self.grammar_id != GUARDED_UNARY_OBSERVATION_GRAMMAR_ID
            or self.operation != "truth-test"
            or not self.guard_domain
            or self.input_count != 1
            or self.output_count != 1
            or self.fast_term.semantic_sha256
            != self.generic_term.semantic_sha256
            or self.fast_term.semantic_sha256
            != self.canonical_term.semantic_sha256
            or not representation_valid
            or not self.fast_source_bindings
            or not fast_sources_valid
            or not frontier_valid
            or not installer_valid
            or not self.guard_source_bindings
            or not self.selected_source_bindings
            or any(re.fullmatch(r"[0-9a-f]{64}", item) is None for item in hashes)
            or self.semantic_sha256 != self.expected_semantic_sha256()
            or self.binding_sha256 != self.expected_binding_sha256()
        ):
            raise GuardedObservationLoweringError(
                "invalid guarded unary observation IR"
            )

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _span_text(root: Path, file: str, start: int, end: int) -> str:
    path = root / file
    lines = path.read_text().splitlines()
    if start < 1 or end < start or end > len(lines):
        raise GuardedObservationLoweringError(
            f"invalid source span: {file}:{start}-{end}"
        )
    return "\n".join(lines[start - 1 : end])


def _resolve_function_body(
    root: Path, symbol: str
) -> tuple[str, str, int, int, str]:
    """Find one complete C function body by source spelling.

    Resolution uses the spelling only after both routes independently selected
    the same opaque predicate.  Its body hash, not the spelling, enters the
    semantic identity.
    """

    candidates: list[tuple[str, str, int, int, str]] = []
    declaration = re.compile(
        rf"(?m)^[^#\n;]*\b{re.escape(symbol)}\s*\([^;{{]*\)\s*\{{"
    )
    for directory in ("Include", "Objects", "Python"):
        base = root / directory
        if not base.is_dir():
            continue
        for path in sorted((*base.rglob("*.h"), *base.rglob("*.c"))):
            text = path.read_text(errors="surrogateescape")
            for match in declaration.finditer(text):
                prefix = text[match.start() : text.find(symbol, match.start())]
                if (
                    re.match(
                        r"\s*(?:if|while|for|switch|return)\b", prefix
                    )
                    is not None
                    or any(token in prefix for token in ("=", "!", "&&", "||"))
                ):
                    continue
                opening = text.find("{", match.start(), match.end())
                depth = 0
                quoted: str | None = None
                escaped = False
                index = opening
                while index < len(text):
                    char = text[index]
                    following = text[index + 1] if index + 1 < len(text) else ""
                    if quoted is not None:
                        if escaped:
                            escaped = False
                        elif char == "\\":
                            escaped = True
                        elif char == quoted:
                            quoted = None
                        index += 1
                        continue
                    if char in {'"', "'"}:
                        quoted = char
                    elif char == "/" and following == "/":
                        newline = text.find("\n", index + 2)
                        index = len(text) if newline < 0 else newline
                    elif char == "/" and following == "*":
                        closing_comment = text.find("*/", index + 2)
                        if closing_comment < 0:
                            break
                        index = closing_comment + 1
                    elif char == "{":
                        depth += 1
                    elif char == "}":
                        depth -= 1
                        if depth == 0:
                            fragment = text[match.start() : index + 1]
                            start = text.count("\n", 0, match.start()) + 1
                            end = text.count("\n", 0, index) + 1
                            candidates.append((
                                symbol,
                                str(path.relative_to(root)),
                                start,
                                end,
                                sha256(fragment.encode()).hexdigest(),
                            ))
                            break
                    index += 1
    unique = tuple(dict.fromkeys(candidates))
    if len(unique) != 1:
        raise GuardedObservationLoweringError(
            f"opaque predicate {symbol!r} has {len(unique)} definitions"
        )
    return unique[0]


def _fast_term(
    body: str,
    *,
    inputs: tuple[str, ...],
    outputs: tuple[str, ...],
    guard_domain: str,
) -> tuple[str, bool | None, str | None, str | None, str | None]:
    normalized = _normalize(body)
    assignments = tuple(re.finditer(
        r"res=(?P<expression>[^;]+);", normalized
    ))
    if (
        not assignments
        and inputs == outputs
        and inputs == ("value",)
        and guard_domain == "exact-bool"
    ):
        return (
            "guard-domain-bool-projection",
            None,
            None,
            None,
            "exact-bool",
        )
    conditional = re.search(
        r"if\((?P<condition>.*?)\)\{(?P<then>.*?)\}"
        r"else\{(?P<else>.*?)\}",
        normalized,
    )
    if conditional is not None:
        then_results = re.findall(r"res=([^;]+);", conditional.group("then"))
        else_results = re.findall(r"res=([^;]+);", conditional.group("else"))
        call = re.match(
            r"(?P<call>[A-Za-z_][A-Za-z0-9_]*)\(",
            conditional.group("condition"),
        )
        if (
            call is not None
            and then_results == ["PyStackRef_False"]
            and else_results == ["PyStackRef_True"]
        ):
            return (
                "opaque-predicate-bool",
                None,
                "negated",
                call.group("call"),
                None,
            )
        if (
            call is not None
            and then_results == ["PyStackRef_True"]
            and else_results == ["PyStackRef_False"]
        ):
            return (
                "opaque-predicate-bool",
                None,
                "identity",
                call.group("call"),
                None,
            )
    if len(assignments) != 1:
        raise GuardedObservationLoweringError(
            "fast unary action has no unique result assignment"
        )
    expression = assignments[0].group("expression")
    if expression == "PyStackRef_False":
        return "constant-bool", False, None, None, None
    if expression == "PyStackRef_True":
        return "constant-bool", True, None, None, None
    match = re.fullmatch(
        r"\(?(?P<call>[A-Za-z_][A-Za-z0-9_]*)\([^?]+\)\)?"
        r"\?PyStackRef_False:PyStackRef_True",
        expression,
    )
    if match is not None:
        return (
            "opaque-predicate-bool",
            None,
            "negated",
            match.group("call"),
            None,
        )
    match = re.fullmatch(
        r"\(?(?P<call>[A-Za-z_][A-Za-z0-9_]*)\([^?]+\)\)?"
        r"\?PyStackRef_True:PyStackRef_False",
        expression,
    )
    if match is not None:
        return (
            "opaque-predicate-bool",
            None,
            "identity",
            match.group("call"),
            None,
        )
    raise GuardedObservationLoweringError(
        "fast unary result is outside the observation grammar"
    )


def _generic_term(
    selected_text: str,
    guard_domain: str,
    *,
    selected_default_true: bool = False,
) -> tuple[str, bool | None, str | None, str | None, str | None]:
    normalized = _normalize(selected_text)
    returns = tuple(re.finditer(
        r"return(?P<negation>!)?"
        r"(?P<call>[A-Za-z_][A-Za-z0-9_]*)\([^;]+\);",
        normalized,
    ))
    predicate_returns = tuple(
        match
        for match in returns
        if match.group("call") not in {"Py_SAFE_DOWNCAST"}
    )
    if len(predicate_returns) == 1:
        match = predicate_returns[0]
        return (
            "opaque-predicate-bool",
            None,
            "negated" if match.group("negation") else "identity",
            match.group("call"),
            None,
        )
    if (
        guard_domain == "exact-bool"
        and "if(v==Py_True)return1;" in normalized
        and "if(v==Py_False)return0;" in normalized
    ):
        return (
            "guard-domain-bool-projection",
            None,
            None,
            None,
            "exact-bool",
        )
    direct = {
        "none-singleton": ("if(v==Py_None)return0;", False),
    }.get(guard_domain)
    if direct is not None and direct[0] in normalized:
        return "constant-bool", direct[1], None, None, None
    if selected_default_true and "return1;" in normalized:
        return "constant-bool", True, None, None, None
    raise GuardedObservationLoweringError(
        "selected generic unary result is outside the observation grammar"
    )


def _required_representation_invariant(
    *,
    fast_body: str,
    selected_generic_text: str,
    guard_domain: str,
    selected_source_bindings: tuple[
        tuple[str, str, int, int, str], ...
    ],
) -> RequiredRepresentationInvariant | None:
    """Recognize a relation-shaped gap without accepting it as a proof."""

    fast = _normalize(fast_body)
    generic = _normalize(selected_generic_text)
    generic_uses_positive_truth = (
        "return(res>0)?1:Py_SAFE_DOWNCAST(res,Py_ssize_t,int);" in generic
    )
    if not generic_uses_positive_truth:
        return None

    measure = re.search(
        r"res=(?P<term>[A-Za-z_][A-Za-z0-9_]*\([^?;]+\))"
        r"\?PyStackRef_True:PyStackRef_False;",
        fast,
    )
    if measure is not None:
        fast_term = measure.group("term")
        measure_name = fast_term.split("(", 1)[0]
        provider = re.search(
            rf"return(?P<term>{re.escape(measure_name)}\([^;]+\));",
            generic,
        )
        if provider is not None:
            draft = RequiredRepresentationInvariant(
                kind="measure-nonnegative",
                guard_domain=guard_domain,
                fast_source_term=fast_term,
                generic_source_term=provider.group("term"),
                selected_source_bindings=selected_source_bindings,
                semantic_sha256="",
                binding_sha256="",
            )
            semantic = _digest({
                "kind": draft.kind,
                "guard_domain": draft.guard_domain,
            })
            result = replace(
                draft,
                semantic_sha256=semantic,
                binding_sha256=_digest({
                    "semantic": semantic,
                    "fast": draft.fast_source_term,
                    "generic": draft.generic_source_term,
                    "sources": draft.selected_source_bindings,
                }),
            )
            result.validate()
            return result

    singleton = re.search(
        r"res=(?P<value>[A-Za-z_][A-Za-z0-9_]*)==&"
        r"(?P<term>[A-Za-z_][A-Za-z0-9_]*\([^?;]+\))"
        r"\?PyStackRef_False:PyStackRef_True;",
        fast,
    )
    provider = re.search(
        r"return(?P<term>[A-Za-z_][A-Za-z0-9_]*\([^;]+\));",
        generic,
    )
    if singleton is not None and provider is not None:
        draft = RequiredRepresentationInvariant(
            kind="singleton-iff-zero-measure",
            guard_domain=guard_domain,
            fast_source_term=singleton.group("term"),
            generic_source_term=provider.group("term"),
            selected_source_bindings=selected_source_bindings,
            semantic_sha256="",
            binding_sha256="",
        )
        semantic = _digest({
            "kind": draft.kind,
            "guard_domain": draft.guard_domain,
        })
        result = replace(
            draft,
            semantic_sha256=semantic,
            binding_sha256=_digest({
                "semantic": semantic,
                "fast": draft.fast_source_term,
                "generic": draft.generic_source_term,
                "sources": draft.selected_source_bindings,
            }),
        )
        result.validate()
        return result
    singleton_branch = re.search(
        r"if\((?P<value>[A-Za-z_][A-Za-z0-9_]*)==&"
        r"(?P<term>[A-Za-z_][A-Za-z0-9_]*\([^)]*\))\)"
        r"\{(?P<then>.*?)\}else\{(?P<else>.*?)\}",
        fast,
    )
    if (
        singleton_branch is not None
        and provider is not None
        and re.findall(
            r"res=([^;]+);", singleton_branch.group("then")
        ) == ["PyStackRef_False"]
        and re.findall(
            r"res=([^;]+);", singleton_branch.group("else")
        ) == ["PyStackRef_True"]
    ):
        draft = RequiredRepresentationInvariant(
            kind="singleton-iff-zero-measure",
            guard_domain=guard_domain,
            fast_source_term=singleton_branch.group("term"),
            generic_source_term=provider.group("term"),
            selected_source_bindings=selected_source_bindings,
            semantic_sha256="",
            binding_sha256="",
        )
        semantic = _digest({
            "kind": draft.kind,
            "guard_domain": draft.guard_domain,
        })
        result = replace(
            draft,
            semantic_sha256=semantic,
            binding_sha256=_digest({
                "semantic": semantic,
                "fast": draft.fast_source_term,
                "generic": draft.generic_source_term,
                "sources": draft.selected_source_bindings,
            }),
        )
        result.validate()
        return result
    return None


def lower_guarded_unary_observation(
    rule: SpecializationRule,
    cpython_root: Path,
    generic_path: GenericPathIR,
) -> GuardedUnaryObservationIR:
    """Lower fast and guard-selected generic C to one checked observation."""

    root = cpython_root.resolve()
    deferred_truth_observation = (
        generic_path.extraction_kind
        == "guard-directed-source-effect-slice"
        and generic_path.semantic_operation == "truth-test"
        and generic_path.input_arity == 1
        and not generic_path.semantic_frontier
        and generic_path.diagnostics == ("relational-c-evidence-required",)
        and tuple(rule.fast_action.inputs) == ("value",)
    )
    validated_default_true = (
        generic_path.extraction_kind
        == "guard-directed-source-effect-slice"
        and generic_path.semantic_operation
        == "truthiness-with-user-code-effects"
        and generic_path.value_domain
        == "to-bool-always-true-construction"
        and generic_path.input_arity == 1
        and len(generic_path.semantic_frontier) == 1
        and generic_path.diagnostics == ()
        and rule.fast_action.kind == "macro"
    )
    if not (deferred_truth_observation or validated_default_true):
        raise GuardedObservationLoweringError(
            "rule/path pair is not a deferred guard-selected unary observation"
        )
    runtime_guard_domains = tuple(
        assumption.relation
        for assumption in generic_path.context.assumptions
        if assumption.kind == "runtime-guard"
    )
    if len(runtime_guard_domains) != 1:
        raise GuardedObservationLoweringError(
            "guarded unary observation has no unique runtime domain"
        )
    if validated_default_true:
        installation_contexts = tuple(
            assumption
            for assumption in generic_path.context.assumptions
            if assumption.kind == "installation-context"
        )
        stability_contexts = tuple(
            assumption
            for assumption in generic_path.context.assumptions
            if assumption.kind == "stability-context"
        )
        if len(installation_contexts) != 1 or len(stability_contexts) != 1:
            raise GuardedObservationLoweringError(
                "validated default truth route lost its stateful context"
            )
        guard_domain = generic_path.value_domain
    else:
        guard_domain = runtime_guard_domains[0]

    all_uop_parts = tuple(
        part
        for part in rule.parts
        if isinstance(part, UopPart)
    )
    if not all_uop_parts:
        raise GuardedObservationLoweringError(
            "guarded unary observation has no action source"
        )
    if deferred_truth_observation:
        action_parts = tuple(
            part
            for part in all_uop_parts
            if part.name == rule.fast_action.uop
        )
        if (
            len(action_parts) != 1
            or action_parts[0].body_text != rule.fast_action.body
            or action_parts[0].body_sha256
            != sha256(rule.fast_action.body.encode()).hexdigest()
        ):
            raise GuardedObservationLoweringError(
                "guarded unary action source and RuleIR disagree"
            )
        bound_fast_parts = action_parts
    else:
        normalized_macro = _normalize(rule.fast_action.body)
        if (
            sum(
                "res=PyStackRef_True;" in _normalize(part.body_text)
                for part in all_uop_parts
            )
            != 1
            or "res=PyStackRef_True;" not in normalized_macro
        ):
            raise GuardedObservationLoweringError(
                "validated default truth action is not uniquely constant"
            )
        bound_fast_parts = all_uop_parts
    if any(
        part.body_sha256 != sha256(part.body_text.encode()).hexdigest()
        for part in bound_fast_parts
    ):
        raise GuardedObservationLoweringError(
            "guarded unary action source and RuleIR disagree"
        )
    fast_source_bindings = tuple(
        (part.name, part.source_line, part.body_sha256)
        for part in bound_fast_parts
    )

    selected_bindings: list[tuple[str, str, int, int, str]] = []
    generic_text: list[str] = []
    for step in generic_path.steps:
        span = step.source_span
        text = _span_text(
            root, span.source_file, span.start_line, span.end_line
        )
        content_hash = sha256(text.encode()).hexdigest()
        if content_hash != span.content_sha256:
            raise GuardedObservationLoweringError(
                "guarded unary observation source span is stale"
            )
        selected_bindings.append((
            step.kind,
            span.source_file,
            span.start_line,
            span.end_line,
            content_hash,
        ))
        if step.kind == "generic-transition":
            generic_text.append(text)

    selected_bindings_tuple = tuple(selected_bindings)
    selected_generic_text = "\n".join(generic_text)
    installer_candidates = tuple(
        binding
        for binding in selected_bindings_tuple
        if binding[0] == "specialization-context"
        and binding[1] == "Python/specialize.c"
        and "specialize(instr,"
        in _normalize(
            _span_text(root, binding[1], binding[2], binding[3])
        )
    )
    if len(installer_candidates) != 1:
        raise GuardedObservationLoweringError(
            "guarded unary observation has no unique installer source"
        )
    context_frontier_bindings = tuple(
        (
            item.primitive_kind,
            item.contract_id,
            item.resolution,
            item.semantic_sha256,
        )
        for item in generic_path.semantic_frontier
    )
    required_invariant = _required_representation_invariant(
        fast_body=rule.fast_action.body,
        selected_generic_text=selected_generic_text,
        guard_domain=guard_domain,
        selected_source_bindings=selected_bindings_tuple,
    )
    if required_invariant is None and rule.fast_action.helper is not None:
        raise GuardedObservationLoweringError(
            "unrelated helper action is outside the unary observation grammar"
        )
    if (
        required_invariant is not None
        and required_invariant.kind == "measure-nonnegative"
    ):
        fast_reader = required_invariant.fast_source_term.split("(", 1)[0]
        generic_reader = (
            required_invariant.generic_source_term.split("(", 1)[0]
        )
        if (
            fast_reader != generic_reader
            or rule.fast_action.helper not in {None, fast_reader}
        ):
            raise GuardedObservationLoweringError(
                "natural-measure routes do not share one source reader"
            )

    primitive_binding = None
    if (
        required_invariant is not None
        and required_invariant.kind == "measure-nonnegative"
    ):
        fast_term = UnaryBooleanObservationTerm(
            kind="natural-measure-bool",
            projection_domain=guard_domain,
        ).with_identity()
        generic_term = fast_term
    elif (
        required_invariant is not None
        and required_invariant.kind == "singleton-iff-zero-measure"
    ):
        if rule.fast_action.helper is not None:
            raise GuardedObservationLoweringError(
                "singleton/measure route unexpectedly gained a helper"
            )
        fast_term = UnaryBooleanObservationTerm(
            kind="singleton-measure-bool",
            projection_domain=guard_domain,
        ).with_identity()
        generic_term = fast_term
    else:
        (
            fast_kind,
            fast_constant,
            fast_polarity,
            fast_primitive,
            fast_projection,
        ) = _fast_term(
            rule.fast_action.body,
            inputs=tuple(rule.fast_action.inputs),
            outputs=tuple(rule.fast_action.outputs),
            guard_domain=guard_domain,
        )
        (
            generic_kind,
            generic_constant,
            generic_polarity,
            generic_primitive,
            generic_projection,
        ) = _generic_term(
            selected_generic_text,
            guard_domain,
            selected_default_true=validated_default_true,
        )
        if fast_kind == "opaque-predicate-bool":
            if fast_primitive != generic_primitive or fast_primitive is None:
                raise GuardedObservationLoweringError(
                    "fast/generic unary predicates do not share one source leaf"
                )
            primitive_binding = _resolve_function_body(root, fast_primitive)
        elif generic_kind == "opaque-predicate-bool":
            raise GuardedObservationLoweringError(
                "generic unary route gained an unmatched predicate"
            )
        primitive_hash = (
            None if primitive_binding is None else primitive_binding[4]
        )
        fast_term = UnaryBooleanObservationTerm(
            kind=fast_kind,
            constant_value=fast_constant,
            predicate_polarity=fast_polarity,
            projection_domain=fast_projection,
            primitive_body_sha256=primitive_hash,
            provenance_primitive=fast_primitive,
        ).with_identity()
        generic_term = UnaryBooleanObservationTerm(
            kind=generic_kind,
            constant_value=generic_constant,
            predicate_polarity=generic_polarity,
            projection_domain=generic_projection,
            primitive_body_sha256=primitive_hash,
            provenance_primitive=generic_primitive,
        ).with_identity()
    if fast_term.semantic_sha256 != generic_term.semantic_sha256:
        raise GuardedObservationLoweringError(
            "fast and selected generic unary observations disagree"
        )

    from .templates.macro_effect_ir import compose_macro_effect
    from .templates.normalize import normalize_rule

    macro_result = compose_macro_effect(normalize_rule(rule))
    macro_effect = macro_result.effect
    if (
        macro_result.status != "ready"
        or macro_effect is None
        or macro_effect.input_extent.key() != (1, 0, 0)
        or macro_effect.output_extent.key() != (1, 0, 0)
    ):
        raise GuardedObservationLoweringError(
            "guarded unary observation lost its 1-to-1 macro effect"
        )
    part_by_name = {
        part.name: part for part in rule.parts if isinstance(part, UopPart)
    }
    guard_bindings = tuple(
        (
            guard.predicate or guard.condition,
            guard.stack_offsets[0],
            guard.predicate_semantic_id or "source-condition-body",
            guard.predicate_semantic_sha256
            or part_by_name[guard.uop].body_sha256,
        )
        for guard in rule.guards
        if len(guard.stack_offsets) == 1 and guard.uop in part_by_name
    )
    if len(guard_bindings) != len(rule.guards) or not guard_bindings:
        raise GuardedObservationLoweringError(
            "guarded unary observation has unresolved guard predicates"
        )
    draft = GuardedUnaryObservationIR(
        schema_version=GUARDED_UNARY_OBSERVATION_IR_SCHEMA_VERSION,
        grammar_id=GUARDED_UNARY_OBSERVATION_GRAMMAR_ID,
        provenance_rule=rule.name,
        operation="truth-test",
        guard_domain=guard_domain,
        input_count=1,
        output_count=1,
        fast_term=fast_term,
        generic_term=generic_term,
        canonical_term=fast_term,
        representation_invariant=required_invariant,
        primitive_source_binding=primitive_binding,
        fast_source_bindings=fast_source_bindings,
        guard_source_bindings=guard_bindings,
        context_frontier_bindings=context_frontier_bindings,
        installer_source_binding=installer_candidates[0],
        selected_source_bindings=selected_bindings_tuple,
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        semantic_sha256="",
        binding_sha256="",
    )
    result = replace(
        draft,
        semantic_sha256=draft.expected_semantic_sha256(),
        binding_sha256=draft.expected_binding_sha256(),
    )
    result.validate()
    return result
