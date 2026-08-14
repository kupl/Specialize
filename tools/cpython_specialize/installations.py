from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _matching,
    _matching_backwards,
    _render,
    _significant,
    _split_arguments,
)
from .extractor import (
    ExtractionError,
    analyze_cpython,
    analyze_cpython_source_file,
)
from .predicate_semantics import (
    PredicateSemanticBinding,
    PredicateSemanticError,
    scan_c_predicate_bindings,
)


INSTALLATION_SCHEMA_VERSION = 3


@dataclass(frozen=True)
class FunctionSpan:
    name: str
    source_line: int
    name_index: int
    parameters: tuple[str | None, ...]
    body_open: int
    body_close: int


@dataclass(frozen=True)
class BranchFact:
    condition: str
    branch_taken: bool
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = ()


@dataclass(frozen=True)
class TargetProvenance:
    target: str
    origin_line: int
    origin_expression: str
    branch_facts: tuple[BranchFact, ...]
    switch_cases: tuple[str, ...]


@dataclass(frozen=True)
class InstallationSite:
    source_file: str
    source_line: int
    installation_kind: str
    function: str
    target_expression: str
    target_candidates: tuple[str, ...]
    resolution: str
    lexical_conditions: tuple[str, ...]
    lexical_predicate_semantics: tuple[PredicateSemanticBinding, ...]
    switch_cases: tuple[str, ...]
    target_provenance: tuple[TargetProvenance, ...]


@dataclass(frozen=True)
class TargetInstallation:
    name: str
    site_lines: tuple[int, ...]
    functions: tuple[str, ...]


@dataclass(frozen=True)
class InstallationReport:
    schema_version: int
    cpython_version: str
    commit: str
    source_files: tuple[str, ...]
    total_specializations: int
    total_install_sites: int
    direct_sites: int
    dataflow_resolved_sites: int
    unresolved_sites: int
    covered_specializations: int
    sites: tuple[InstallationSite, ...]
    installed_targets: tuple[TargetInstallation, ...]
    dynamic_target_expressions: tuple[str, ...]
    not_statically_installed: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def predicate_semantic_bindings_for_target(
    report: InstallationReport, target: str
) -> tuple[PredicateSemanticBinding, ...]:
    bindings: list[PredicateSemanticBinding] = []
    for site in report.sites:
        if target not in site.target_candidates:
            continue
        bindings.extend(site.lexical_predicate_semantics)
        for provenance in site.target_provenance:
            if provenance.target != target:
                continue
            for fact in provenance.branch_facts:
                bindings.extend(fact.predicate_semantics)
    return tuple(dict.fromkeys(bindings))


def _installation_predicate_bindings(
    condition: str,
) -> tuple[PredicateSemanticBinding, ...]:
    try:
        return scan_c_predicate_bindings(
            condition, source_context="installation"
        )
    except PredicateSemanticError as error:
        raise ExtractionError(
            f"installation predicate semantics changed: {error}"
        ) from error


def _branch_fact(condition: str, branch_taken: bool) -> BranchFact:
    return BranchFact(
        condition=condition,
        branch_taken=branch_taken,
        predicate_semantics=_installation_predicate_bindings(condition),
    )


def _lexical_predicate_bindings(
    conditions: tuple[str, ...],
) -> tuple[PredicateSemanticBinding, ...]:
    return tuple(
        binding
        for condition in conditions
        for binding in _installation_predicate_bindings(condition)
    )


def _strip_preprocessor_directives(source: str) -> str:
    """Blank preprocessor logical lines while preserving source coordinates.

    The CPython analyzer lexer intentionally groups token-pasting and macro
    stringification fragments such as ``#field`` into opaque tokens. Braces
    embedded in those tokens must not be mixed with ordinary C function braces
    when installation sites are analyzed. Conditional directive lines are
    blanked, but their ordinary C bodies remain visible.
    """

    result: list[str] = []
    continuation = False
    for line in source.splitlines(keepends=True):
        directive = continuation or line.lstrip().startswith("#")
        logical = line.rstrip("\r\n").rstrip()
        continuation = directive and logical.endswith("\\")
        if directive:
            result.append(
                "".join(
                    "\n" if char == "\n" else "\r" if char == "\r" else " "
                    for char in line
                )
            )
        else:
            result.append(line)
    return "".join(result)


def _function_spans(tokens: list[Any]) -> tuple[FunctionSpan, ...]:
    spans: list[FunctionSpan] = []
    for index, token in enumerate(tokens[:-1]):
        if tokens[index + 1].text != "(":
            continue
        try:
            parameters_close = _matching(tokens, index + 1, "(", ")")
        except CacheConstructionError:
            continue
        body_open = parameters_close + 1
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        # Control-flow constructs also match the token shape above.
        if token.text in {"if", "for", "while", "switch"}:
            continue
        body_close = _matching(tokens, body_open, "{", "}")
        parameters = tuple(
            (
                next(
                    (
                        item.text
                        for item in reversed(parameter)
                        if item.text not in {"*", "[", "]"}
                    ),
                    None,
                )
                if parameter
                else None
            )
            for parameter in _split_arguments(tokens[index + 2 : parameters_close])
        )
        spans.append(
            FunctionSpan(
                name=token.text,
                source_line=token.line,
                name_index=index,
                parameters=parameters,
                body_open=body_open,
                body_close=body_close,
            )
        )
    # C has no nested function definitions. Keeping only outermost spans also
    # avoids interpreting function-like constructs inside bodies as functions.
    result = [
        span
        for span in spans
        if not any(
            other.body_open < span.body_open < span.body_close < other.body_close
            for other in spans
        )
    ]
    return tuple(sorted(result, key=lambda span: span.body_open))


def _brace_pairs(tokens: list[Any]) -> dict[int, int]:
    pairs: dict[int, int] = {}
    stack: list[int] = []
    for index, token in enumerate(tokens):
        if token.text == "{":
            stack.append(index)
        elif token.text == "}":
            if not stack:
                raise CacheConstructionError(
                    f"unmatched closing brace at line {token.line}"
                )
            pairs[stack.pop()] = index
    if stack:
        raise CacheConstructionError(
            f"unclosed brace at line {tokens[stack[-1]].line}"
        )
    return pairs


def _if_condition(tokens: list[Any], body_open: int) -> str | None:
    if body_open == 0 or tokens[body_open - 1].text != ")":
        return None
    condition_close = body_open - 1
    condition_open = _matching_backwards(tokens, condition_close, "(", ")")
    if condition_open == 0 or tokens[condition_open - 1].text != "if":
        return None
    return _render(tokens[condition_open + 1 : condition_close])


def _lexical_conditions(
    tokens: list[Any], call_index: int, brace_pairs: dict[int, int]
) -> tuple[str, ...]:
    conditions = [
        condition
        for body_open, body_close in sorted(brace_pairs.items())
        if body_open < call_index < body_close
        for condition in [_if_condition(tokens, body_open)]
        if condition is not None
    ]
    # Outer conditions come first, making the report stable and readable.
    return tuple(conditions)


def _branch_facts(
    tokens: list[Any], token_index: int, brace_pairs: dict[int, int]
) -> tuple[BranchFact, ...]:
    """Return structured facts for braced if/else blocks containing a token.

    The older ``lexical_conditions`` field records only positive ``if``
    bodies.  Target provenance also needs the negative fact carried by an
    ``else`` body, which is essential for the COMPARE_OP_STR selector check.
    """

    close_to_open = {close: open_ for open_, close in brace_pairs.items()}

    def if_chain_prefix(body_open: int) -> list[BranchFact]:
        """Facts required to reach an ``if`` that follows ``else``.

        For ``if (a) {...} else if (b) {...}``, entering the second body
        establishes both ``not a`` and ``b``.  Recurse so longer else-if
        chains retain every preceding negative edge.
        """

        if body_open == 0 or tokens[body_open - 1].text != ")":
            return []
        condition_open = _matching_backwards(tokens, body_open - 1, "(", ")")
        if_index = condition_open - 1
        if if_index <= 0 or tokens[if_index].text != "if":
            return []
        if tokens[if_index - 1].text != "else":
            return []
        previous_close = if_index - 2
        if previous_close < 0 or tokens[previous_close].text != "}":
            return []
        previous_open = close_to_open.get(previous_close)
        if previous_open is None:
            return []
        previous_condition = _if_condition(tokens, previous_open)
        if previous_condition is None:
            return []
        return if_chain_prefix(previous_open) + [
            _branch_fact(previous_condition, False)
        ]

    facts: list[BranchFact] = []
    for body_open, body_close in sorted(brace_pairs.items()):
        if not (body_open < token_index < body_close):
            continue
        condition = _if_condition(tokens, body_open)
        if condition is not None:
            facts.extend(if_chain_prefix(body_open))
            facts.append(_branch_fact(condition, True))
            continue
        else_index = body_open - 1
        if else_index < 1 or tokens[else_index].text != "else":
            continue
        previous_close = else_index - 1
        if tokens[previous_close].text != "}":
            continue
        previous_open = close_to_open.get(previous_close)
        if previous_open is None:
            continue
        condition = _if_condition(tokens, previous_open)
        if condition is not None:
            facts.extend(if_chain_prefix(previous_open))
            facts.append(_branch_fact(condition, False))
    # Nested braces can expose the same chain prefix more than once.  Preserve
    # source order while removing exact duplicates.
    return tuple(dict.fromkeys(facts))


def _switch_cases(
    tokens: list[Any], call_index: int, brace_pairs: dict[int, int]
) -> tuple[str, ...]:
    containing_switches: list[tuple[int, int]] = []
    for body_open, body_close in brace_pairs.items():
        if not (body_open < call_index < body_close):
            continue
        if body_open == 0 or tokens[body_open - 1].text != ")":
            continue
        condition_open = _matching_backwards(tokens, body_open - 1, "(", ")")
        if condition_open > 0 and tokens[condition_open - 1].text == "switch":
            containing_switches.append((body_open, body_close))

    result: list[str] = []
    for body_open, _ in sorted(containing_switches):
        depth = 0
        active: list[str] = []
        case_has_body = False
        cursor = body_open + 1
        while cursor < call_index:
            text = tokens[cursor].text
            if text == "{":
                if depth == 0 and active:
                    case_has_body = True
                depth += 1
            elif text == "}":
                depth -= 1
            elif depth == 0 and text in {"case", "default"}:
                if case_has_body:
                    active = []
                colon = cursor + 1
                while colon < call_index and tokens[colon].text != ":":
                    colon += 1
                if colon >= call_index:
                    break
                label = (
                    "default"
                    if text == "default"
                    else _render(tokens[cursor + 1 : colon])
                )
                # Consecutive labels represent intentional C fallthrough.
                active.append(label)
                case_has_body = False
                cursor = colon
            elif depth == 0 and text == "break":
                active = []
                case_has_body = False
            elif depth == 0 and active and text not in {";"}:
                case_has_body = True
            cursor += 1
        result.extend(active)
    return tuple(result)


def _containing_function(
    functions: tuple[FunctionSpan, ...], token_index: int
) -> FunctionSpan | None:
    containing = [
        function
        for function in functions
        if function.body_open < token_index < function.body_close
    ]
    if len(containing) > 1:
        raise CacheConstructionError("nested C function definitions are unsupported")
    return containing[0] if containing else None


def _direct_targets(expression: tuple[Any, ...], known: set[str]) -> set[str]:
    return {item.text for item in expression if item.text in known}


def _assignments_before(
    tokens: list[Any], function: FunctionSpan, name: str, before: int
) -> tuple[tuple[Any, ...], ...]:
    expressions: list[tuple[Any, ...]] = []
    cursor = function.body_open + 1
    limit = min(before, function.body_close)
    while cursor + 1 < limit:
        if tokens[cursor].text != name or tokens[cursor + 1].text != "=":
            cursor += 1
            continue
        end = cursor + 2
        nesting = 0
        while end < limit:
            if tokens[end].text in {"(", "[", "{"}:
                nesting += 1
            elif tokens[end].text in {")",
                "]",
                "}",
            }:
                nesting -= 1
            if tokens[end].text == ";" and nesting == 0:
                break
            end += 1
        expressions.append(tuple(tokens[cursor + 2 : end]))
        cursor = end + 1
    return tuple(expressions)


def _assignments_with_origins_before(
    tokens: list[Any], function: FunctionSpan, name: str, before: int
) -> tuple[tuple[int, tuple[Any, ...]], ...]:
    assignments: list[tuple[int, tuple[Any, ...]]] = []
    cursor = function.body_open + 1
    limit = min(before, function.body_close)
    while cursor + 1 < limit:
        if tokens[cursor].text != name or tokens[cursor + 1].text != "=":
            cursor += 1
            continue
        end = cursor + 2
        nesting = 0
        while end < limit:
            if tokens[end].text in {"(", "[", "{"}:
                nesting += 1
            elif tokens[end].text in {")", "]", "}"}:
                nesting -= 1
            if tokens[end].text == ";" and nesting == 0:
                break
            end += 1
        assignments.append((cursor, tuple(tokens[cursor + 2 : end])))
        cursor = end + 1
    return tuple(assignments)


@dataclass(frozen=True)
class _ResolvedTarget:
    target: str
    origin_index: int
    origin_expression: str
    expression_facts: tuple[BranchFact, ...] = ()


def _top_level_ternary(
    expression: tuple[Any, ...],
) -> tuple[tuple[Any, ...], tuple[Any, ...], tuple[Any, ...]] | None:
    nesting = 0
    question: int | None = None
    nested_ternaries = 0
    for index, token in enumerate(expression):
        if token.text in {"(", "[", "{"}:
            nesting += 1
            continue
        if token.text in {")", "]", "}"}:
            nesting -= 1
            continue
        if nesting != 0:
            continue
        if token.text == "?":
            if question is None:
                question = index
            else:
                nested_ternaries += 1
        elif token.text == ":" and question is not None:
            if nested_ternaries:
                nested_ternaries -= 1
            else:
                return (
                    expression[:question],
                    expression[question + 1 : index],
                    expression[index + 1 :],
                )
    return None


def _direct_target_provenance(
    expression: tuple[Any, ...],
    known: set[str],
    origin_index: int,
    facts: tuple[BranchFact, ...] = (),
) -> set[_ResolvedTarget]:
    ternary = _top_level_ternary(expression)
    if ternary is not None:
        condition_tokens, if_true, if_false = ternary
        condition = _render(condition_tokens)
        return _direct_target_provenance(
            if_true,
            known,
            origin_index,
            facts + (_branch_fact(condition, True),),
        ) | _direct_target_provenance(
            if_false,
            known,
            origin_index,
            facts + (_branch_fact(condition, False),),
        )
    rendered = _render(expression)
    return {
        _ResolvedTarget(
            target=item.text,
            origin_index=origin_index,
            origin_expression=rendered,
            expression_facts=facts,
        )
        for item in expression
        if item.text in known
    }


def _resolve_expression_provenance(
    tokens: list[Any],
    expression: tuple[Any, ...],
    known: set[str],
    functions: tuple[FunctionSpan, ...],
    context: FunctionSpan,
    before: int,
    origin_index: int,
    active: frozenset[tuple[str, str]],
) -> set[_ResolvedTarget]:
    result = _direct_target_provenance(expression, known, origin_index)
    identifiers = {item.text for item in expression}
    for identifier in identifiers:
        key = (context.name, identifier)
        if key in active:
            continue
        nested_active = active | {key}
        for assignment_index, assigned in _assignments_with_origins_before(
            tokens, context, identifier, before
        ):
            result.update(
                _resolve_expression_provenance(
                    tokens,
                    assigned,
                    known,
                    functions,
                    context,
                    assignment_index,
                    assignment_index,
                    nested_active,
                )
            )
        parameter_indices = [
            index
            for index, parameter in enumerate(context.parameters)
            if parameter == identifier
        ]
        for parameter_index in parameter_indices:
            for call_index, arguments in _call_arguments(tokens, context):
                if parameter_index >= len(arguments):
                    raise CacheConstructionError(
                        f"call to {context.name} changed arity at "
                        f"line {tokens[call_index].line}"
                    )
                caller = _containing_function(functions, call_index)
                if caller is None:
                    continue
                result.update(
                    _resolve_expression_provenance(
                        tokens,
                        arguments[parameter_index],
                        known,
                        functions,
                        caller,
                        call_index,
                        call_index,
                        nested_active,
                    )
                )
    return result


def _materialize_provenance(
    tokens: list[Any],
    resolved: set[_ResolvedTarget],
    brace_pairs: dict[int, int],
) -> tuple[TargetProvenance, ...]:
    provenance = {
        TargetProvenance(
            target=item.target,
            origin_line=tokens[item.origin_index].line,
            origin_expression=item.origin_expression,
            branch_facts=(
                _branch_facts(tokens, item.origin_index, brace_pairs)
                + item.expression_facts
            ),
            switch_cases=_switch_cases(tokens, item.origin_index, brace_pairs),
        )
        for item in resolved
    }
    return tuple(
        sorted(
            provenance,
            key=lambda item: (
                item.target,
                item.origin_line,
                item.origin_expression,
                tuple((fact.condition, fact.branch_taken) for fact in item.branch_facts),
                item.switch_cases,
            ),
        )
    )


def _call_arguments(
    tokens: list[Any], function: FunctionSpan
) -> tuple[tuple[int, tuple[tuple[Any, ...], ...]], ...]:
    calls: list[tuple[int, tuple[tuple[Any, ...], ...]]] = []
    for index, token in enumerate(tokens[:-1]):
        if (
            token.text != function.name
            or tokens[index + 1].text != "("
            or index == function.name_index
        ):
            continue
        close = _matching(tokens, index + 1, "(", ")")
        calls.append(
            (index, _split_arguments(tokens[index + 2 : close]))
        )
    return tuple(calls)


def _resolve_expression(
    tokens: list[Any],
    expression: tuple[Any, ...],
    known: set[str],
    functions: tuple[FunctionSpan, ...],
    context: FunctionSpan,
    before: int,
    active: frozenset[tuple[str, str]],
) -> set[str]:
    result = _direct_targets(expression, known)
    identifiers = {item.text for item in expression}
    for identifier in identifiers:
        key = (context.name, identifier)
        if key in active:
            continue
        nested_active = active | {key}
        for assigned in _assignments_before(tokens, context, identifier, before):
            result.update(
                _resolve_expression(
                    tokens,
                    assigned,
                    known,
                    functions,
                    context,
                    before,
                    nested_active,
                )
            )
        parameter_indices = [
            index
            for index, parameter in enumerate(context.parameters)
            if parameter == identifier
        ]
        for parameter_index in parameter_indices:
            for call_index, arguments in _call_arguments(tokens, context):
                if parameter_index >= len(arguments):
                    raise CacheConstructionError(
                        f"call to {context.name} changed arity at "
                        f"line {tokens[call_index].line}"
                    )
                caller = _containing_function(functions, call_index)
                if caller is None:
                    continue
                result.update(
                    _resolve_expression(
                        tokens,
                        arguments[parameter_index],
                        known,
                        functions,
                        caller,
                        call_index,
                        nested_active,
                    )
                )
    return result


def _installation_sites(
    tokens: list[Any], specialization_names: tuple[str, ...]
) -> tuple[InstallationSite, ...]:
    known = set(specialization_names)
    functions = _function_spans(tokens)
    braces = _brace_pairs(tokens)
    sites: list[InstallationSite] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "specialize" or tokens[index + 1].text != "(":
            continue
        function = _containing_function(functions, index)
        if function is None:
            # This excludes the declaration/definition of specialize itself.
            continue
        arguments_close = _matching(tokens, index + 1, "(", ")")
        arguments = _split_arguments(tokens[index + 2 : arguments_close])
        if len(arguments) != 2:
            raise CacheConstructionError(
                f"specialize call at line {token.line} changed arity"
            )
        target_tokens = arguments[1]
        expression = _render(target_tokens)
        direct = _direct_targets(target_tokens, known)
        resolved = _resolve_expression_provenance(
            tokens,
            tuple(target_tokens),
            known,
            functions,
            function,
            index,
            index,
            frozenset(),
        )
        candidates = tuple(sorted({item.target for item in resolved}))
        lexical_conditions = _lexical_conditions(tokens, index, braces)
        sites.append(
            InstallationSite(
                source_file="Python/specialize.c",
                source_line=token.line,
                installation_kind="specialize_call",
                function=function.name,
                target_expression=expression,
                target_candidates=candidates,
                resolution=(
                    "direct" if direct else "dataflow" if candidates else "dynamic"
                ),
                lexical_conditions=lexical_conditions,
                lexical_predicate_semantics=(
                    _lexical_predicate_bindings(lexical_conditions)
                ),
                switch_cases=_switch_cases(tokens, index, braces),
                target_provenance=_materialize_provenance(
                    tokens, resolved, braces
                ),
            )
        )
    return tuple(sites)


def _bytecode_store_sites(
    tokens: list[Any], specialization_names: tuple[str, ...]
) -> tuple[InstallationSite, ...]:
    known = set(specialization_names)
    braces = _brace_pairs(tokens)
    sites: list[InstallationSite] = []
    for index, token in enumerate(tokens[:-1]):
        if (
            token.text != "FT_ATOMIC_STORE_UINT8_RELAXED"
            or tokens[index + 1].text != "("
        ):
            continue
        close = _matching(tokens, index + 1, "(", ")")
        arguments = _split_arguments(tokens[index + 2 : close])
        if len(arguments) != 2 or "op . code" not in _render(arguments[0]):
            continue
        containing_blocks = sorted(
            (
                (body_open, body_close)
                for body_open, body_close in braces.items()
                if body_open < index < body_close
            ),
            key=lambda pair: pair[0],
        )
        if not containing_blocks:
            continue
        body_open, body_close = containing_blocks[-1]
        context_name = next(
            (
                item.text
                for item in reversed(tokens[max(0, body_open - 30) : body_open])
                if item.text.startswith("_SPECIALIZE_")
            ),
            "bytecode_specializing_op",
        )
        context = FunctionSpan(
            name=context_name,
            source_line=tokens[body_open].line,
            name_index=body_open,
            parameters=(),
            body_open=body_open,
            body_close=body_close,
        )
        direct = _direct_targets(arguments[1], known)
        resolved = _resolve_expression_provenance(
            tokens,
            arguments[1],
            known,
            (),
            context,
            index,
            index,
            frozenset(),
        )
        candidates = tuple(sorted({item.target for item in resolved}))
        if not candidates:
            continue
        lexical_conditions = _lexical_conditions(tokens, index, braces)
        sites.append(
            InstallationSite(
                source_file="Python/bytecodes.c",
                source_line=token.line,
                installation_kind="bytecode_atomic_store",
                function=context_name,
                target_expression=_render(arguments[1]),
                target_candidates=candidates,
                resolution=("direct" if direct else "dataflow"),
                lexical_conditions=lexical_conditions,
                lexical_predicate_semantics=(
                    _lexical_predicate_bindings(lexical_conditions)
                ),
                switch_cases=(),
                target_provenance=_materialize_provenance(
                    tokens, resolved, braces
                ),
            )
        )
    return tuple(sites)


def build_installation_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    specialize_source: Path | None = None,
) -> InstallationReport:
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    specialize_path = (
        session.cpython_root / "Python" / "specialize.c"
        if specialize_source is None
        else specialize_source.resolve()
    )
    bytecodes_path = (
        session.cpython_root / "Python" / "bytecodes.c"
        if bytecodes_source is None
        else bytecodes_source.resolve()
    )
    if not specialize_path.is_file():
        raise ExtractionError(f"missing specialization source: {specialize_path}")
    if not bytecodes_path.is_file():
        raise ExtractionError(f"missing bytecode source: {bytecodes_path}")
    lexer = session.analyzer.lexer
    specialize_tokens = _significant(
        lexer.tokenize(
            _strip_preprocessor_directives(specialize_path.read_text()),
            filename=str(specialize_path),
        ),
        lexer,
    )
    bytecode_tokens = _significant(
        lexer.tokenize(
            _strip_preprocessor_directives(bytecodes_path.read_text()),
            filename=str(bytecodes_path),
        ),
        lexer,
    )
    names = session.specialization_names()
    sites = (
        _installation_sites(specialize_tokens, names)
        + _bytecode_store_sites(bytecode_tokens, names)
    )
    target_sites: dict[str, list[InstallationSite]] = {}
    for site in sites:
        for target in site.target_candidates:
            target_sites.setdefault(target, []).append(site)
    installed_targets = tuple(
        TargetInstallation(
            name=name,
            site_lines=tuple(site.source_line for site in target_sites[name]),
            functions=tuple(sorted({site.function for site in target_sites[name]})),
        )
        for name in sorted(target_sites)
    )
    unresolved = tuple(
        sorted({site.target_expression for site in sites if not site.target_candidates})
    )
    missing = tuple(name for name in names if name not in target_sites)
    return InstallationReport(
        schema_version=INSTALLATION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        source_files=("Python/specialize.c", "Python/bytecodes.c"),
        total_specializations=len(names),
        total_install_sites=len(sites),
        direct_sites=sum(site.resolution == "direct" for site in sites),
        dataflow_resolved_sites=sum(
            site.resolution == "dataflow" for site in sites
        ),
        unresolved_sites=sum(site.resolution == "dynamic" for site in sites),
        covered_specializations=len(target_sites),
        sites=sites,
        installed_targets=installed_targets,
        dynamic_target_expressions=unresolved,
        not_statically_installed=missing,
    )
