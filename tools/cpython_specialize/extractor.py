from __future__ import annotations

import hashlib
import importlib
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Iterable

from .ir import (
    SCHEMA_VERSION,
    ActionPrecondition,
    CacheEntry,
    DeoptEdge,
    ExitCondition,
    FastAction,
    FlushPart,
    GuardAtom,
    RuntimeEffect,
    SkipPart,
    SourceRef,
    SpecializationRule,
    StackEffect,
    StateCounterAccess,
    StackSlot,
    UopPart,
)
from .predicate_semantics import (
    PREDICATE_SEMANTIC_CATALOG,
    PredicateSemanticError,
)
from .guard_condition_semantics import (
    GuardConditionSemanticError,
    bind_guard_condition_semantics,
)


# Source-level helper boundaries whose arithmetic operation can be recovered
# without consulting an opcode spelling.  Keeping this allow-list narrow is
# deliberate: an unknown helper must remain an unresolved semantic boundary
# instead of being guessed from its name.
_PURE_BINARY_HELPER_OPERATIONS = {
    "_PyCompactLong_Add": "add",
    "_PyCompactLong_Multiply": "multiply",
    "_PyCompactLong_Subtract": "subtract",
    "_PyLong_Add": "add",
    "_PyLong_Multiply": "multiply",
    "_PyLong_Subtract": "subtract",
}

_PURE_BINARY_RESULT_HELPERS = frozenset(
    (*_PURE_BINARY_HELPER_OPERATIONS, "_PyFloat_FromDouble_ConsumeInputs")
)

# Reviewed local projections whose result has one authoritative stack-value
# provenance.  Identity is not implied: a managed dictionary is derived from
# its owner, while a StackRef conversion preserves the object.  Unknown calls
# are never followed as provenance edges.
_ACTION_STACK_PROVENANCE_HELPERS = frozenset(
    {
        "PyStackRef_AsPyObjectBorrow",
        "PyStackRef_AsPyObjectSteal",
        "_PyObject_GetManagedDict",
    }
)

class ExtractionError(RuntimeError):
    pass


@dataclass(frozen=True)
class ExtractionSession:
    cpython_root: Path
    analyzer: ModuleType
    analysis: Any
    cpython_version: str
    commit: str

    def specialization_names(self) -> tuple[str, ...]:
        return tuple(
            sorted(
                name
                for name, instruction in self.analysis.instructions.items()
                if instruction.family is not None
                and instruction.family.name != name
            )
        )


def _load_cases_analyzer(cpython_root: Path) -> ModuleType:
    generator_dir = cpython_root / "Tools" / "cases_generator"
    if not generator_dir.is_dir():
        raise ExtractionError(f"missing CPython cases generator: {generator_dir}")

    # CPython's cases generator uses top-level imports such as ``import lexer``
    # and ``import parser``.  Consequently Python's normal module cache would
    # silently combine the analyzer from one CPython checkout with the parser
    # from another when several revisions are inspected in one process.  Keep
    # already-created ExtractionSession objects valid, but evict cached
    # cases-generator modules before loading a different checkout.
    generator_dir = generator_dir.resolve()
    cached_analyzer = sys.modules.get("analyzer")
    cached_file = getattr(cached_analyzer, "__file__", None)
    if cached_file is not None and Path(cached_file).resolve().parent == generator_dir:
        return cached_analyzer
    for name, module in tuple(sys.modules.items()):
        module_file = getattr(module, "__file__", None)
        if module_file is None:
            continue
        module_parent = Path(module_file).resolve().parent
        if (
            module_parent.name == "cases_generator"
            and module_parent != generator_dir
        ):
            del sys.modules[name]
    sys.path.insert(0, str(generator_dir))
    try:
        analyzer = importlib.import_module("analyzer")
    finally:
        sys.path.pop(0)
    return analyzer


def _cpython_version(cpython_root: Path) -> str:
    patchlevel = (cpython_root / "Include" / "patchlevel.h").read_text()
    match = re.search(r'^#define\s+PY_VERSION\s+"([^"]+)"', patchlevel, re.MULTILINE)
    if match is None:
        raise ExtractionError("PY_VERSION not found in Include/patchlevel.h")
    return match.group(1)


def _git_commit(cpython_root: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(cpython_root), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def cpython_source_identity(cpython_root: Path) -> tuple[str, str]:
    """Return a checkout identity without running the cases analyzer.

    Run-level failure reporting must still identify the input revision when
    source discovery itself cannot construct an `ExtractionSession`.
    """

    cpython_root = cpython_root.resolve()
    return _cpython_version(cpython_root), _git_commit(cpython_root)


def analyze_cpython(cpython_root: Path) -> ExtractionSession:
    cpython_root = cpython_root.resolve()
    return analyze_cpython_source_file(
        cpython_root,
        cpython_root / "Python" / "bytecodes.c",
    )


def analyze_cpython_source_file(
    cpython_root: Path, source_file: Path
) -> ExtractionSession:
    """Analyze an explicit bytecodes DSL file using one CPython toolchain.

    The source identity deliberately remains that of ``cpython_root``.  This
    entry point lets mutation evaluation feed a content-addressed temporary
    source file through the real cases-generator parser without constructing
    a fake checkout or rewriting the reviewed checkout in place.
    """

    cpython_root = cpython_root.resolve()
    source_file = source_file.resolve()
    analyzer = _load_cases_analyzer(cpython_root)
    if not source_file.is_file():
        raise ExtractionError(f"missing bytecode definitions: {source_file}")
    cpython_version, commit = cpython_source_identity(cpython_root)
    return ExtractionSession(
        cpython_root=cpython_root,
        analyzer=analyzer,
        analysis=analyzer.analyze_files([str(source_file)]),
        cpython_version=cpython_version,
        commit=commit,
    )


def _slot(item: Any, used_names: set[str]) -> StackSlot:
    used = getattr(item, "used", item.name in used_names)
    return StackSlot(item.name, item.size, item.peek, used)


def _stack_effect(uop: Any) -> StackEffect:
    used_names = set(_token_texts(uop))
    return StackEffect(
        tuple(_slot(item, used_names) for item in uop.stack.inputs),
        tuple(_slot(item, used_names) for item in uop.stack.outputs),
    )


def _body_token_objects(uop: Any) -> list[Any]:
    """Return analyzer body tokens across CPython parser representations.

    CPython 3.13 exposes a uop body directly as a token list, while newer
    cases-generator revisions wrap the same stream in a ``Block`` with a
    ``tokens()`` iterator.  This adapter erases that parser API difference;
    downstream extraction still validates the token sequence itself.
    """

    body = uop.body
    tokens = getattr(body, "tokens", None)
    if callable(tokens):
        return list(tokens())
    if isinstance(body, (list, tuple)) and all(
        hasattr(token, "text") for token in body
    ):
        return list(body)
    raise ExtractionError(
        f"{uop.name}: unsupported analyzer body representation {type(body)!r}"
    )


def _token_texts(uop: Any) -> list[str]:
    return [token.text for token in _body_token_objects(uop)]


def _body_open_line(uop: Any) -> int:
    body = uop.body
    opening = getattr(body, "open", None)
    if opening is not None and hasattr(opening, "line"):
        return int(opening.line)
    tokens = _body_token_objects(uop)
    if tokens and hasattr(tokens[0], "line"):
        return int(tokens[0].line)
    raise ExtractionError(f"{uop.name}: body source line is unavailable")


def _matching_open_token(
    tokens: list[str], close_index: int, opening: str, closing: str
) -> int | None:
    depth = 1
    for index in range(close_index - 1, -1, -1):
        token = tokens[index]
        if token == closing:
            depth += 1
        elif token == opening:
            depth -= 1
            if depth == 0:
                return index
    return None


def _enclosing_if_condition(tokens: list[str], index: int) -> list[str] | None:
    """Recover the condition hidden by ``if (condition) { EXIT_IF(true); }``.

    CPython's generated-case DSL deliberately spells some exits this way.  The
    literal macro argument is not the semantic guard: the closest enclosing C
    ``if`` is.  Keeping the braces on a stack also handles nested blocks.
    """

    open_blocks: list[int] = []
    for cursor, token in enumerate(tokens[:index]):
        if token == "{":
            open_blocks.append(cursor)
        elif token == "}" and open_blocks:
            open_blocks.pop()

    for open_block in reversed(open_blocks):
        close_paren = open_block - 1
        if close_paren < 0 or tokens[close_paren] != ")":
            continue
        open_paren = _matching_open_token(tokens, close_paren, "(", ")")
        if open_paren is None or open_paren == 0 or tokens[open_paren - 1] != "if":
            continue
        return tokens[open_paren + 1 : close_paren]
    return None


def _statement_tokens(tokens: list[str], index: int) -> list[str]:
    start = index
    while start > 0 and tokens[start - 1] not in {";", "{", "}"}:
        start -= 1
    end = index
    while end < len(tokens) and tokens[end] != ";":
        end += 1
    if end < len(tokens):
        end += 1
    return tokens[start:end]


def _state_counter_accesses(uop: Any) -> tuple[StateCounterAccess, ...]:
    """Extract every direct access to reviewed interpreter state counters."""

    tokens = _token_texts(uop)
    counters = {"py_recursion_remaining"}
    accesses: list[StateCounterAccess] = []
    for index, token in enumerate(tokens):
        if token not in counters:
            continue
        direct_tstate = (
            index >= 2 and tokens[index - 2 : index] == ["tstate", "->"]
        )
        following = tokens[index + 1] if index + 1 < len(tokens) else ""
        if direct_tstate and following == "--":
            access_kind = "postfix-decrement"
            delta = -1
        elif direct_tstate and following == "++":
            access_kind = "postfix-increment"
            delta = 1
        elif direct_tstate and following in {"=", "+=", "-=", "*=", "/="}:
            access_kind = "unsupported-write"
            delta = 0
        elif direct_tstate:
            access_kind = "read"
            delta = 0
        else:
            access_kind = "unsupported-reference"
            delta = 0
        condition_tokens = _enclosing_if_condition(tokens, index)
        statement = " ".join(_statement_tokens(tokens, index))
        accesses.append(
            StateCounterAccess(
                target=f"tstate->{token}" if direct_tstate else token,
                access_kind=access_kind,
                delta=delta,
                condition=(
                    " ".join(condition_tokens)
                    if condition_tokens is not None
                    else ""
                ),
                source_line=_body_open_line(uop),
                statement_sha256=hashlib.sha256(
                    statement.encode("utf-8")
                ).hexdigest(),
            )
        )
    return tuple(accesses)


def _exit_conditions(tokens: list[str], uop_name: str) -> list[tuple[str, list[str]]]:
    exits: list[tuple[str, list[str]]] = []
    index = 0
    while index < len(tokens):
        exit_kind = tokens[index]
        if exit_kind not in {"EXIT_IF", "DEOPT_IF"}:
            index += 1
            continue
        if index + 1 >= len(tokens) or tokens[index + 1] != "(":
            raise ExtractionError(f"{uop_name}: malformed {exit_kind}")
        depth = 1
        cursor = index + 2
        condition: list[str] = []
        while cursor < len(tokens) and depth:
            token = tokens[cursor]
            if token == "(":
                depth += 1
            elif token == ")":
                depth -= 1
                if depth == 0:
                    break
            condition.append(token)
            cursor += 1
        if depth != 0:
            raise ExtractionError(f"{uop_name}: unterminated {exit_kind}")
        if condition == ["true"]:
            enclosing_condition = _enclosing_if_condition(tokens, index)
            if enclosing_condition is not None:
                condition = enclosing_condition
        exits.append((exit_kind, condition))
        index = cursor + 1
    return exits


def _first_macro_argument(tokens: list[str]) -> list[str]:
    result: list[str] = []
    depth = 0
    for token in tokens:
        if token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
        elif token == "," and depth == 0:
            break
        result.append(token)
    return result


def _runtime_effect_calls(
    tokens: list[str], uop_name: str
) -> list[tuple[str, list[str]]]:
    effects: list[tuple[str, list[str]]] = []
    index = 0
    while index < len(tokens):
        primitive = tokens[index]
        if primitive not in {"ERROR_IF", "ERROR_NO_POP"}:
            index += 1
            continue
        if index + 1 >= len(tokens) or tokens[index + 1] != "(":
            raise ExtractionError(f"{uop_name}: malformed {primitive}")
        depth = 1
        cursor = index + 2
        arguments: list[str] = []
        while cursor < len(tokens) and depth:
            token = tokens[cursor]
            if token == "(":
                depth += 1
            elif token == ")":
                depth -= 1
                if depth == 0:
                    break
            arguments.append(token)
            cursor += 1
        if depth != 0:
            raise ExtractionError(f"{uop_name}: unterminated {primitive}")
        effects.append((primitive, arguments))
        index = cursor + 1
    return effects


def _classify_runtime_effect(
    primitive: str, condition: list[str], uop_tokens: list[str]
) -> str:
    if primitive == "ERROR_NO_POP" and "PyFloat_FromDouble" in uop_tokens:
        return "allocation_failure"
    if (
        primitive == "ERROR_IF"
        and ("NULL" in condition or "PyStackRef_IsNull" in condition)
        and any(helper in uop_tokens for helper in _PURE_BINARY_RESULT_HELPERS)
    ):
        # The pure exact-number helpers admitted above do not dispatch to
        # Python code.  In the initial profile their null result is the
        # excluded allocation-failure outcome.
        return "allocation_failure"
    if "PyStackRef_IsNull" in condition:
        return "allocation_or_helper_failure"
    return "python_exception"


def _extract_runtime_effects(uops: Iterable[Any]) -> tuple[RuntimeEffect, ...]:
    effects: list[RuntimeEffect] = []
    for uop in uops:
        tokens = _token_texts(uop)
        for primitive, arguments in _runtime_effect_calls(tokens, uop.name):
            condition_tokens = (
                _first_macro_argument(arguments) if primitive == "ERROR_IF" else []
            )
            effects.append(
                RuntimeEffect(
                    uop=uop.name,
                    primitive=primitive,
                    condition=(
                        " ".join(condition_tokens) if condition_tokens else None
                    ),
                    classification=_classify_runtime_effect(
                        primitive, condition_tokens, tokens
                    ),
                    source_line=_body_open_line(uop),
                )
            )
    return tuple(effects)


def _direct_negated_predicate(condition: list[str]) -> str | None:
    predicate, _ = _direct_negated_predicate_call(condition)
    if predicate is not None:
        return predicate
    # Preserve the syntactic head of compound guards such as
    # ``! Py_TYPE(o)->tp_as_mapping``.  This is classification evidence only:
    # the catalog binding below remains restricted to a complete predicate
    # call, so a field projection cannot inherit semantics from its name.
    if len(condition) >= 3 and condition[0] == "!" and condition[2] == "(":
        return condition[1]
    return None


def _direct_negated_predicate_call(
    condition: list[str],
) -> tuple[str | None, tuple[tuple[str, ...], ...]]:
    if len(condition) < 4 or condition[0] != "!" or condition[2] != "(":
        return None, ()
    arguments, close_index = _balanced_call_contents(
        condition, 2, "guard predicate"
    )
    if close_index != len(condition) - 1:
        return None, ()
    return condition[1], _split_arguments(arguments)


def _physical_stack_offset(items: list[Any]) -> str:
    symbolic: list[str] = []
    constant = 0
    for item in items:
        size = str(item.size).strip()
        if not size:
            constant += 1
        elif size.isdecimal():
            constant += int(size)
        else:
            symbolic.append(size)
    if constant:
        symbolic.append(str(constant))
    return " + ".join(symbolic) if symbolic else "0"


def _balanced_call_contents(
    tokens: list[str], open_index: int, context: str
) -> tuple[list[str], int]:
    if open_index >= len(tokens) or tokens[open_index] != "(":
        raise ExtractionError(f"{context}: malformed call")
    depth = 1
    cursor = open_index + 1
    contents: list[str] = []
    while cursor < len(tokens) and depth:
        token = tokens[cursor]
        if token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
            if depth == 0:
                return contents, cursor
        contents.append(token)
        cursor += 1
    raise ExtractionError(f"{context}: unterminated call")


def _split_arguments(tokens: list[str]) -> tuple[tuple[str, ...], ...]:
    if not tokens:
        return ()
    arguments: list[tuple[str, ...]] = []
    current: list[str] = []
    depth = 0
    for token in tokens:
        if token in {"(", "[", "{"}:
            depth += 1
        elif token in {")", "]", "}"}:
            depth -= 1
        if token == "," and depth == 0:
            arguments.append(tuple(current))
            current = []
        else:
            current.append(token)
    arguments.append(tuple(current))
    return tuple(arguments)


def _resolve_action_alias(
    name: str, aliases: dict[str, str], stack_names: set[str]
) -> str | None:
    seen: set[str] = set()
    current = name
    while current in aliases and current not in seen:
        seen.add(current)
        current = aliases[current]
    return current if current in stack_names else None


def _action_operand(
    expression: tuple[str, ...],
    aliases: dict[str, str],
    stack_names: set[str],
) -> tuple[str, str] | None:
    candidates: list[tuple[str, str]] = []
    for token in expression:
        resolved = _resolve_action_alias(token, aliases, stack_names)
        if resolved is not None:
            candidates.append((token, resolved))
    unique = tuple(dict.fromkeys(candidates))
    if len(unique) != 1:
        return None
    return unique[0]


def _action_aliases(uop: Any) -> dict[str, str]:
    tokens = _token_texts(uop)
    stack_names = {item.name for item in uop.stack.inputs}
    aliases: dict[str, str] = {}
    for index, token in enumerate(tokens):
        if token != "=" or index == 0 or index + 1 >= len(tokens):
            continue
        local = tokens[index - 1]
        helper = tokens[index + 1]
        if (
            helper not in _ACTION_STACK_PROVENANCE_HELPERS
            or index + 2 >= len(tokens)
            or tokens[index + 2] != "("
        ):
            continue
        arguments, _ = _balanced_call_contents(
            tokens, index + 2, f"{uop.name}: alias {local}"
        )
        split = _split_arguments(arguments)
        if len(split) != 1:
            continue
        operand = _action_operand(split[0], aliases, stack_names)
        if operand is not None:
            aliases[local] = operand[1]
    return aliases


def _extract_action_preconditions(uop: Any) -> tuple[ActionPrecondition, ...]:
    token_objects = _body_token_objects(uop)
    tokens = [token.text for token in token_objects]
    aliases = _action_aliases(uop)
    stack_inputs = list(uop.stack.inputs)
    stack_names = {item.name for item in stack_inputs}
    input_indices = {item.name: index for index, item in enumerate(stack_inputs)}
    preconditions: list[ActionPrecondition] = []

    index = 0
    while index < len(tokens):
        if tokens[index] != "assert":
            index += 1
            continue
        if index + 1 >= len(tokens) or tokens[index + 1] != "(":
            raise ExtractionError(f"{uop.name}: malformed assert")
        condition, close_index = _balanced_call_contents(
            tokens, index + 1, f"{uop.name}: assert"
        )

        predicate: str | None = None
        argument_tokens: tuple[tuple[str, ...], ...] = ()
        if len(condition) >= 3 and condition[1] == "(":
            nested, nested_close = _balanced_call_contents(
                condition, 1, f"{uop.name}: assert predicate"
            )
            if nested_close == len(condition) - 1:
                predicate = condition[0]
                argument_tokens = _split_arguments(nested)

        source_operands: list[str] = []
        stack_operands: list[str] = []
        all_operands_resolved = True
        for argument in argument_tokens:
            operand = _action_operand(argument, aliases, stack_names)
            if operand is None:
                all_operands_resolved = False
                continue
            source_operand, stack_operand = operand
            source_operands.append(source_operand)
            stack_operands.append(stack_operand)

        offsets = tuple(
            len(stack_inputs) - input_indices[name] - 1
            for name in stack_operands
        )
        physical_offsets = tuple(
            _physical_stack_offset(stack_inputs[input_indices[name] + 1 :])
            for name in stack_operands
        )
        semantic_kind = "unresolved"
        semantic_binding = None
        try:
            entry = PREDICATE_SEMANTIC_CATALOG.resolve(
                predicate, len(argument_tokens), "fast-action-assert"
            )
            if entry is not None:
                if (
                    not all_operands_resolved
                    or len(stack_operands) != len(argument_tokens)
                ):
                    raise PredicateSemanticError(
                        f"unresolved stack operand for {predicate}/{len(argument_tokens)}"
                    )
                semantic_binding = PREDICATE_SEMANTIC_CATALOG.bind(
                    predicate=predicate,
                    arity=len(argument_tokens),
                    source_context="fast-action-assert",
                    operands=tuple(source_operands),
                    logical_bindings=tuple(stack_operands),
                    physical_bindings=physical_offsets,
                )
                semantic_kind = entry.semantic_kind
        except PredicateSemanticError as error:
            raise ExtractionError(f"{uop.name}: {error}") from error
        preconditions.append(
            ActionPrecondition(
                predicate=predicate,
                condition=" ".join(condition),
                semantic_kind=semantic_kind,
                operands=tuple(source_operands),
                stack_operands=tuple(stack_operands),
                stack_offsets=offsets,
                stack_offset_expressions=physical_offsets,
                source_line=getattr(
                    token_objects[index], "line", _body_open_line(uop)
                ),
                predicate_semantic_id=(
                    semantic_binding.entry_id if semantic_binding else None
                ),
                predicate_semantic_sha256=(
                    semantic_binding.semantic_sha256
                    if semantic_binding
                    else None
                ),
            )
        )
        index = close_index + 1
    return tuple(preconditions)


def _guard_operands_and_offsets(
    uop: Any,
    condition: list[str] | None = None,
) -> tuple[tuple[str, ...], tuple[int, ...], tuple[str, ...]]:
    used_names = set(_token_texts(uop))
    # In 3.13 a single guard uop commonly contains several independent unary
    # exits (for example one exact-type test per operand).  Newer analyzers
    # split those guards and their established offset protocol intentionally
    # binds every live input, so condition-local narrowing is a legacy parser
    # adaptation only.
    condition_names = set(condition or ())
    condition_inputs = (
        {
            item.name
            for item in uop.stack.inputs
            if item.name in condition_names
        }
        if isinstance(uop.body, (list, tuple))
        else set()
    )
    used = [
        (index, item)
        for index, item in enumerate(uop.stack.inputs)
        if getattr(item, "used", item.name in used_names)
        and item.name != "unused"
        and (not condition_inputs or item.name in condition_inputs)
    ]
    return (
        tuple(item.name for _, item in used),
        tuple(len(uop.stack.inputs) - index - 1 for index, _ in used),
        tuple(
            _physical_stack_offset(list(uop.stack.inputs[index + 1 :]))
            for index, _ in used
        ),
    )


def _predicate_guard_operands_and_offsets(
    uop: Any,
    condition: list[str],
) -> tuple[
    str | None,
    tuple[str, ...],
    tuple[str, ...],
    tuple[str, ...],
]:
    predicate, arguments = _direct_negated_predicate_call(condition)
    if predicate is None:
        return _direct_negated_predicate(condition), (), (), ()

    stack_inputs = list(uop.stack.inputs)
    stack_names = {item.name for item in stack_inputs}
    input_indices = {item.name: index for index, item in enumerate(stack_inputs)}
    aliases = _action_aliases(uop)
    resolved = tuple(
        _action_operand(argument, aliases, stack_names)
        for argument in arguments
    )
    if resolved and all(item is not None for item in resolved):
        logical = tuple(item[1] for item in resolved if item is not None)
        physical = tuple(
            _physical_stack_offset(stack_inputs[input_indices[name] + 1 :])
            for name in logical
        )
        source = tuple(" ".join(argument).strip() for argument in arguments)
        return predicate, source, logical, physical

    contextual = tuple(" ".join(argument).strip() for argument in arguments)
    return predicate, contextual, contextual, ()


def _assigned_helper(uop: Any) -> str | None:
    tokens = _token_texts(uop)
    output_names = {item.name for item in uop.stack.outputs}
    for index in range(1, len(tokens) - 2):
        if tokens[index] != "=":
            continue
        if tokens[index - 1] not in output_names:
            continue
        candidate = tokens[index + 1]
        if tokens[index + 2] == "(" and candidate.startswith(("_Py", "Py")):
            if candidate.startswith("PyStackRef_"):
                continue
            return candidate
    # Older DSL revisions assign the semantic result to a local [res_o]
    # before converting it into the declared stack output.  Recognize only
    # reviewed pure-binary boundaries; accepting an arbitrary local call
    # would risk treating bookkeeping/conversion helpers as the operation.
    for index, candidate in enumerate(tokens[:-1]):
        if (
            candidate in _PURE_BINARY_RESULT_HELPERS
            and tokens[index + 1] == "("
        ):
            return candidate
    return None


def _semantic_operation(uop: Any, helper: str | None) -> str | None:
    if helper in _PURE_BINARY_HELPER_OPERATIONS:
        return _PURE_BINARY_HELPER_OPERATIONS[helper]

    tokens = _token_texts(uop)
    # CPython's exact-float fast uops compute [dres] directly from the two
    # [ob_fval] fields.  Preserve the actual C operator in the proof IR so a
    # regenerated backend cannot silently prove addition for a changed body.
    if (
        helper == "_PyFloat_FromDouble_ConsumeInputs"
        or "PyFloat_FromDouble" in tokens
    ):
        for index, token in enumerate(tokens[:-1]):
            if token != "ob_fval":
                continue
            operations = {"+": "add", "*": "multiply", "-": "subtract"}
            if tokens[index + 1] in operations:
                return operations[tokens[index + 1]]
    return None


def _uop_part(uop: Any) -> UopPart:
    body_text = " ".join(_token_texts(uop))
    return UopPart(
        kind="uop",
        name=uop.name,
        caches=tuple(CacheEntry(cache.name, cache.size) for cache in uop.caches),
        source_line=_body_open_line(uop),
        annotations=tuple(uop.annotations),
        stack=_stack_effect(uop),
        body_sha256=hashlib.sha256(body_text.encode("utf-8")).hexdigest(),
        state_counter_accesses=_state_counter_accesses(uop),
        body_text=body_text,
    )


def _classify_exit(condition: list[str]) -> str:
    # The compact-int helpers document their null result as a non-raising
    # signal: it can mean either that the result is not compact or that the
    # opportunistic allocation failed.  In both cases EXIT_IF lowers to the
    # family deopt target; it is not a Python allocation exception.  Merely
    # mentioning PyStackRef_IsNull is not sufficient: CALL and iterator
    # specializations also use the NULL stack sentinel as an input guard.
    if condition == ["PyStackRef_IsNull", "(", "res", ")"]:
        return "non_raising_fallback"
    if "increfed" in condition or "_Py_IsOwnedByCurrentThread" in condition:
        return "free_threaded_retry"
    if condition == ["true"]:
        return "unconditional_deopt"
    return "specialization_guard"


def _extract_exits_and_guards(
    uops: Iterable[Any],
) -> tuple[tuple[ExitCondition, ...], tuple[GuardAtom, ...]]:
    all_exits: list[ExitCondition] = []
    guards: list[GuardAtom] = []
    for uop in uops:
        exits = _exit_conditions(_token_texts(uop), uop.name)
        if not exits:
            continue
        operands, offsets, offset_expressions = _guard_operands_and_offsets(uop)
        for exit_kind, condition in exits:
            (
                predicate,
                predicate_operands,
                predicate_logical_bindings,
                predicate_physical_bindings,
            ) = _predicate_guard_operands_and_offsets(
                uop, condition
            )
            classification = _classify_exit(condition)
            all_exits.append(
                ExitCondition(
                    uop=uop.name,
                    exit_kind=exit_kind,
                    condition=" ".join(condition),
                    classification=classification,
                    source_line=_body_open_line(uop),
                )
            )
            if classification != "specialization_guard":
                continue
            semantic_binding = None
            try:
                entry = PREDICATE_SEMANTIC_CATALOG.resolve(
                    predicate, len(predicate_operands), "guard"
                )
                if entry is not None:
                    semantic_binding = PREDICATE_SEMANTIC_CATALOG.bind(
                        predicate=predicate,
                        arity=len(predicate_operands),
                        source_context="guard",
                        operands=predicate_operands,
                        logical_bindings=predicate_logical_bindings,
                        physical_bindings=predicate_physical_bindings,
                    )
            except PredicateSemanticError as error:
                raise ExtractionError(f"{uop.name}: {error}") from error
            condition_text = " ".join(condition)
            try:
                condition_semantic_binding = bind_guard_condition_semantics(
                    condition_text,
                    exit_kind,
                )
            except GuardConditionSemanticError as error:
                raise ExtractionError(f"{uop.name}: {error}") from error
            guards.append(
                GuardAtom(
                    uop=uop.name,
                    exit_kind=exit_kind,
                    condition=condition_text,
                    predicate=predicate,
                    operands=operands,
                    stack_offsets=offsets,
                    stack_offset_expressions=offset_expressions,
                    source_line=_body_open_line(uop),
                    predicate_semantic_id=(
                        semantic_binding.entry_id if semantic_binding else None
                    ),
                    predicate_semantic_sha256=(
                        semantic_binding.semantic_sha256
                        if semantic_binding
                        else None
                    ),
                    condition_semantic_id=(
                        condition_semantic_binding.entry_id
                        if condition_semantic_binding
                        else None
                    ),
                    condition_semantic_sha256=(
                        condition_semantic_binding.semantic_sha256
                        if condition_semantic_binding
                        else None
                    ),
                    predicate_operands=predicate_operands,
                    predicate_logical_bindings=predicate_logical_bindings,
                    predicate_physical_bindings=predicate_physical_bindings,
                )
            )
    return tuple(all_exits), tuple(guards)


def _extract_fast_action(
    uops: Iterable[Any], opcode_name: str, instruction_line: int
) -> FastAction:
    uops = list(uops)
    expected_name = f"_{opcode_name}"
    candidates = [uop for uop in uops if uop.name == expected_name]
    if len(candidates) == 0:
        if not uops:
            raise ExtractionError(f"{opcode_name}: expanded macro has no uops")
        return FastAction(
            kind="macro",
            uop=f"macro:{opcode_name}",
            helper=None,
            semantic_operation=None,
            inputs=tuple(item.name for item in uops[0].stack.inputs),
            outputs=tuple(item.name for item in uops[-1].stack.outputs),
            source_line=instruction_line,
            body=" ".join(
                f"/* {uop.name} */ {' '.join(_token_texts(uop))}" for uop in uops
            ),
            trusted_contract=f"trusted:macro:{opcode_name}",
            preconditions=(),
        )
    if len(candidates) != 1:
        raise ExtractionError(f"{opcode_name}: duplicate fast uop {expected_name}")
    uop = candidates[0]
    helper = _assigned_helper(uop)
    # StackRef conversion calls transport an already-computed Python object;
    # they are not the semantic implementation of the opcode fast path.
    if helper is not None and helper.startswith("PyStackRef_"):
        helper = None
    return FastAction(
        kind="uop",
        uop=uop.name,
        helper=helper,
        semantic_operation=_semantic_operation(uop, helper),
        inputs=tuple(item.name for item in uop.stack.inputs),
        outputs=tuple(item.name for item in uop.stack.outputs),
        source_line=_body_open_line(uop),
        body=" ".join(_token_texts(uop)),
        trusted_contract=(
            f"trusted:{helper}" if helper is not None else f"trusted:uop:{uop.name}"
        ),
        preconditions=_extract_action_preconditions(uop),
    )


def _instruction_source_line(instruction: Any, uops: Iterable[Any]) -> int:
    where = getattr(instruction, "where", None)
    if where is not None and hasattr(where, "line"):
        return int(where.line)
    lines = tuple(_body_open_line(uop) for uop in uops)
    if lines:
        return min(lines)
    raise ExtractionError(
        f"{instruction.name}: instruction source line is unavailable"
    )


def extract_from_session(
    session: ExtractionSession, opcode_name: str
) -> SpecializationRule:
    analyzer = session.analyzer
    analysis = session.analysis
    try:
        instruction = analysis.instructions[opcode_name]
    except KeyError as error:
        raise ExtractionError(f"unknown opcode: {opcode_name}") from error
    if instruction.family is None or instruction.family.name == opcode_name:
        raise ExtractionError(f"{opcode_name} is not a specialization family member")

    uops = [part for part in instruction.parts if isinstance(part, analyzer.Uop)]
    exits, guards = _extract_exits_and_guards(uops)
    runtime_effects = _extract_runtime_effects(uops)
    parts: list[UopPart | SkipPart | FlushPart] = []
    for part in instruction.parts:
        if isinstance(part, analyzer.Uop):
            parts.append(_uop_part(part))
        elif isinstance(part, analyzer.Skip):
            parts.append(SkipPart("skip", part.name, part.size))
        elif isinstance(part, analyzer.Flush):
            parts.append(FlushPart("flush"))
        else:
            raise ExtractionError(
                f"{opcode_name}: unsupported macro part {type(part).__name__}"
            )

    instruction_line = _instruction_source_line(instruction, uops)
    return SpecializationRule(
        schema_version=SCHEMA_VERSION,
        name=opcode_name,
        opcode=analysis.opmap[opcode_name],
        family=instruction.family.name,
        source=SourceRef(
            cpython_version=session.cpython_version,
            commit=session.commit,
            file="Python/bytecodes.c",
            line=instruction_line,
        ),
        parts=tuple(parts),
        exits=exits,
        runtime_effects=runtime_effects,
        guards=guards,
        fast_action=_extract_fast_action(uops, opcode_name, instruction_line),
        deopt=DeoptEdge(
            target=instruction.family.name,
            reason="specialization family guard exit",
        ),
    )


def extract_specialization(cpython_root: Path, opcode_name: str) -> SpecializationRule:
    return extract_from_session(analyze_cpython(cpython_root), opcode_name)
