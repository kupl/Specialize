from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _op_body,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython
from .installations import BranchFact, build_installation_report
from .source_effect_ir import SourceEffectIndex, SourceEvidenceBinding


# Schema v3 distinguishes the retained-input and consuming ownership/error
# protocols (including cleanup mode, output arity, and EXIT_IF/DEOPT_IF).
UNICODE_ADD_CONSTRUCTION_SCHEMA_VERSION = 4
INSTALL_FUNCTION = "_Py_Specialize_BinaryOp"
PLAIN_TARGET = "BINARY_OP_ADD_UNICODE"
INPLACE_TARGET = "BINARY_OP_INPLACE_ADD_UNICODE"
SAME_TYPE_REJECTION = "! Py_IS_TYPE ( lhs , Py_TYPE ( rhs ) )"
EXACT_LHS_SELECTOR = "PyUnicode_CheckExact ( lhs )"
STORE_ALIAS_SELECTOR = (
    "to_store && PyStackRef_AsPyObjectBorrow "
    "( locals [ next . op . arg ] ) == lhs"
)

EXPECTED_PATHS = {
    PLAIN_TARGET: (
        (SAME_TYPE_REJECTION, False),
        (EXACT_LHS_SELECTOR, True),
        (STORE_ALIAS_SELECTOR, False),
    ),
    INPLACE_TARGET: (
        (SAME_TYPE_REJECTION, False),
        (EXACT_LHS_SELECTOR, True),
        (STORE_ALIAS_SELECTOR, True),
    ),
}


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    switch_cases: tuple[str, ...]
    branch_facts: tuple[BranchFact, ...]
    generic_binding_capability: str = ""
    action_binding_capability: str = ""
    route_binding_capability: str = ""
    atomic_contract_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class GenericProtocolEvidence:
    bytecode_source_file: str
    generic_op: str
    generic_op_line: int
    calls_binary_dispatch_table: bool
    error_no_pop: bool
    success_cleanup_protocol: str
    dispatch_source_file: str
    add_dispatch_helper: str
    inplace_dispatch_helper: str
    add_dispatch_line: int
    inplace_dispatch_line: int
    abstract_source_file: str
    add_function_line: int
    inplace_add_function_line: int
    add_tries_number_slot: bool
    add_falls_back_to_sq_concat: bool
    inplace_tries_inplace_then_add_slots: bool
    inplace_falls_back_to_sq_inplace_or_concat: bool


@dataclass(frozen=True)
class UnicodeHelperEvidence:
    source_file: str
    concat_function_line: int
    append_function_line: int
    modifiable_helper: str
    exact_type_uses_sequence_table: bool
    number_add_slot_is_null: bool
    sequence_concat_is_unicode_concat: bool
    concat_checks_overflow_and_allocation: bool
    append_checks_overflow_and_allocation: bool
    append_may_resize_or_allocate: bool
    append_clears_left_on_error: bool


@dataclass(frozen=True)
class FastStepEvidence:
    op: str
    source_line: int
    helper: str
    exact_operand_assertions: bool
    error_primitive: str
    preserves_inputs_until_error: bool
    output_arity: int
    guard_exit_primitive: str | None
    requires_next_store_fast: bool
    guards_target_local_alias: bool
    closes_left_before_append: bool
    clears_target_local: bool


@dataclass(frozen=True)
class UnicodeAddConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    generic_protocol: GenericProtocolEvidence
    unicode_helpers: UnicodeHelperEvidence
    plain_fast_step: FastStepEvidence
    inplace_fast_step: FastStepEvidence
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _require_fragment(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _line_containing(text: str, fragment: str, owner: str) -> int:
    matches = [
        line_number
        for line_number, line in enumerate(text.splitlines(), 1)
        if fragment in line
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {owner} line containing {fragment!r}, got {len(matches)}"
        )
    return matches[0]


def _installation_paths(cpython_root: Path, install_body: str) -> tuple[InstallationPath, ...]:
    case_fragment = (
        "case NB_ADD : case NB_INPLACE_ADD : "
        "if ( ! Py_IS_TYPE ( lhs , Py_TYPE ( rhs ) ) ) { break ; } "
        "if ( PyUnicode_CheckExact ( lhs ) )"
    )
    for fragment in (
        case_fragment,
        "_Py_CODEUNIT next = instr [ INLINE_CACHE_ENTRIES_BINARY_OP + 1 ]",
        "bool to_store = ( next . op . code == STORE_FAST )",
        f"if ( {STORE_ALIAS_SELECTOR} )",
        "specialize ( instr , BINARY_OP_INPLACE_ADD_UNICODE ) ; return",
        "specialize ( instr , BINARY_OP_ADD_UNICODE ) ; return",
    ):
        _require_fragment(install_body, fragment, INSTALL_FUNCTION)

    installation_report = build_installation_report(cpython_root)
    sites = {}
    for target in (PLAIN_TARGET, INPLACE_TARGET):
        matches = [
            site
            for site in installation_report.sites
            if site.function == INSTALL_FUNCTION
            and site.target_candidates == (target,)
        ]
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        site = matches[0]
        if site.switch_cases != ("NB_ADD", "NB_INPLACE_ADD"):
            raise CacheConstructionError(f"{target} switch cases changed")
        sites[target] = site
    if sites[INPLACE_TARGET].source_line >= sites[PLAIN_TARGET].source_line:
        raise CacheConstructionError("unicode-add installation order changed")

    return tuple(
        InstallationPath(
            target=target,
            source_line=sites[target].source_line,
            switch_cases=sites[target].switch_cases,
            branch_facts=tuple(
                BranchFact(condition, direction)
                for condition, direction in EXPECTED_PATHS[target]
            ),
        )
        for target in (PLAIN_TARGET, INPLACE_TARGET)
    )


def _generic_protocol(
    bytecode_tokens: list[Any],
    abstract_tokens: list[Any],
    ceval_text: str,
) -> GenericProtocolEvidence:
    generic_line, generic_tokens = _op_body(bytecode_tokens, "_BINARY_OP")
    generic_body = _render(generic_tokens)
    for fragment in (
        "_PyEval_BinaryOps [ oparg ] ( lhs_o , rhs_o )",
        "if ( res_o == NULL ) { ERROR_NO_POP ( ) ; }",
    ):
        _require_fragment(generic_body, fragment, "_BINARY_OP")
    retained_cleanup = "l = lhs ; r = rhs ; DEAD ( lhs ) ; DEAD ( rhs )" in generic_body
    consuming_cleanup = "DECREF_INPUTS ( )" in generic_body
    if retained_cleanup == consuming_cleanup:
        raise CacheConstructionError(
            "generic binary op must select one success cleanup protocol"
        )

    add_tokens = _function_body(abstract_tokens, "PyNumber_Add")
    add_body = _render(add_tokens)
    for fragment in (
        "BINARY_OP1 ( v , w , NB_SLOT ( nb_add ) , \"+\" )",
        "PySequenceMethods * m = Py_TYPE ( v ) -> tp_as_sequence",
        "m && m -> sq_concat",
        "( * m -> sq_concat ) ( v , w )",
    ):
        _require_fragment(add_body, fragment, "PyNumber_Add")

    inplace_tokens = _function_body(abstract_tokens, "PyNumber_InPlaceAdd")
    inplace_body = _render(inplace_tokens)
    for fragment in (
        "BINARY_IOP1 ( v , w , NB_SLOT ( nb_inplace_add ) , NB_SLOT ( nb_add ) , \"+=\" )",
        "binaryfunc func = m -> sq_inplace_concat",
        "if ( func == NULL ) func = m -> sq_concat",
        "result = func ( v , w )",
    ):
        _require_fragment(inplace_body, fragment, "PyNumber_InPlaceAdd")

    return GenericProtocolEvidence(
        bytecode_source_file="Python/bytecodes.c",
        generic_op="_BINARY_OP",
        generic_op_line=generic_line,
        calls_binary_dispatch_table=True,
        error_no_pop=True,
        success_cleanup_protocol=(
            "retained-inputs+cleanup-uops"
            if retained_cleanup
            else "consuming-decref-inputs"
        ),
        dispatch_source_file="Python/ceval.c",
        add_dispatch_helper="PyNumber_Add",
        inplace_dispatch_helper="PyNumber_InPlaceAdd",
        add_dispatch_line=_line_containing(
            ceval_text, "[NB_ADD] = PyNumber_Add", "NB_ADD dispatch"
        ),
        inplace_dispatch_line=_line_containing(
            ceval_text,
            "[NB_INPLACE_ADD] = PyNumber_InPlaceAdd",
            "NB_INPLACE_ADD dispatch",
        ),
        abstract_source_file="Objects/abstract.c",
        add_function_line=add_tokens[0].line,
        inplace_add_function_line=inplace_tokens[0].line,
        add_tries_number_slot=True,
        add_falls_back_to_sq_concat=True,
        inplace_tries_inplace_then_add_slots=True,
        inplace_falls_back_to_sq_inplace_or_concat=True,
    )


def _unicode_helpers(
    unicode_tokens: list[Any], unicode_text: str
) -> UnicodeHelperEvidence:
    concat_tokens = _function_body(unicode_tokens, "PyUnicode_Concat")
    concat_body = _render(concat_tokens)
    for fragment in (
        "if ( left_len > PY_SSIZE_T_MAX - right_len )",
        "result = PyUnicode_New ( new_len , maxchar )",
        "_PyUnicode_FastCopyCharacters ( result , 0 , left , 0 , left_len )",
        "_PyUnicode_FastCopyCharacters ( result , left_len , right , 0 , right_len )",
    ):
        _require_fragment(concat_body, fragment, "PyUnicode_Concat")

    append_tokens = _function_body(unicode_tokens, "PyUnicode_Append")
    append_body = _render(append_tokens)
    for fragment in (
        "if ( left_len > PY_SSIZE_T_MAX - right_len )",
        "unicode_resize ( p_left , new_len )",
        "res = PyUnicode_New ( new_len , maxchar )",
        "Py_CLEAR ( * p_left )",
    ):
        _require_fragment(append_body, fragment, "PyUnicode_Append")
    modifiable_helpers = tuple(
        helper
        for helper in ("_PyUnicode_IsModifiable", "unicode_modifiable")
        if f"if ( {helper} ( left )" in append_body
    )
    if len(modifiable_helpers) != 1:
        raise CacheConstructionError(
            "PyUnicode_Append modifiable helper protocol changed"
        )

    for fragment in (
        "0,              /*nb_add*/",
        "PyUnicode_Concat,   /* sq_concat */",
        "&unicode_as_sequence,         /* tp_as_sequence */",
    ):
        _require_fragment(unicode_text, fragment, "unicode slot table")

    return UnicodeHelperEvidence(
        source_file="Objects/unicodeobject.c",
        concat_function_line=concat_tokens[0].line,
        append_function_line=append_tokens[0].line,
        modifiable_helper=modifiable_helpers[0],
        exact_type_uses_sequence_table=True,
        number_add_slot_is_null=True,
        sequence_concat_is_unicode_concat=True,
        concat_checks_overflow_and_allocation=True,
        append_checks_overflow_and_allocation=True,
        append_may_resize_or_allocate=True,
        append_clears_left_on_error=True,
    )


def _fast_steps(bytecode_tokens: list[Any]) -> tuple[FastStepEvidence, FastStepEvidence]:
    plain_line, plain_tokens = _op_body(bytecode_tokens, "_BINARY_OP_ADD_UNICODE")
    plain_body = _render(plain_tokens)
    for fragment in (
        "assert ( PyUnicode_CheckExact ( left_o ) )",
        "assert ( PyUnicode_CheckExact ( right_o ) )",
        "PyUnicode_Concat ( left_o , right_o )",
        "INPUTS_DEAD ( )",
    ):
        _require_fragment(plain_body, fragment, "_BINARY_OP_ADD_UNICODE")
    plain_retained = "if ( res_o == NULL ) { ERROR_NO_POP ( ) ; }" in plain_body
    plain_consuming = all(
        fragment in plain_body
        for fragment in (
            "PyStackRef_CLOSE_SPECIALIZED ( right , _PyUnicode_ExactDealloc )",
            "PyStackRef_CLOSE_SPECIALIZED ( left , _PyUnicode_ExactDealloc )",
            "ERROR_IF ( res_o == NULL )",
        )
    )
    if plain_retained == plain_consuming:
        raise CacheConstructionError(
            "unicode plain fast step must select one ownership/error protocol"
        )

    inplace_line, inplace_tokens = _op_body(
        bytecode_tokens, "_BINARY_OP_INPLACE_ADD_UNICODE"
    )
    inplace_body = _render(inplace_tokens)
    for fragment in (
        "assert ( next_instr -> op . code == STORE_FAST )",
        "PyStackRef_CLOSE_SPECIALIZED ( left , _PyUnicode_ExactDealloc )",
        "PyUnicode_Append ( & temp , right_o )",
        "* target_local = PyStackRef_NULL",
    ):
        _require_fragment(
            inplace_body, fragment, "_BINARY_OP_INPLACE_ADD_UNICODE"
        )
    if inplace_body.index("PyStackRef_CLOSE_SPECIALIZED") > inplace_body.index(
        "PyUnicode_Append"
    ):
        raise CacheConstructionError("unicode inplace close/append order changed")
    inplace_retained = all(
        fragment in inplace_body
        for fragment in (
            "EXIT_IF ( PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o )",
            "ERROR_IF ( temp == NULL )",
        )
    )
    inplace_consuming = all(
        fragment in inplace_body
        for fragment in (
            "DEOPT_IF ( PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o )",
            "if ( temp == NULL ) { * target_local = PyStackRef_NULL ; ERROR_IF ( true ) ; }",
            "* target_local = PyStackRef_FromPyObjectSteal ( temp )",
            "SKIP_OVER ( 1 )",
        )
    )
    if inplace_retained == inplace_consuming:
        raise CacheConstructionError(
            "unicode inplace fast step must select one result/store protocol"
        )

    return (
        FastStepEvidence(
            op="_BINARY_OP_ADD_UNICODE",
            source_line=plain_line,
            helper="PyUnicode_Concat",
            exact_operand_assertions=True,
            error_primitive="ERROR_NO_POP" if plain_retained else "ERROR_IF",
            preserves_inputs_until_error=plain_retained,
            output_arity=3 if plain_retained else 1,
            guard_exit_primitive=None,
            requires_next_store_fast=False,
            guards_target_local_alias=False,
            closes_left_before_append=False,
            clears_target_local=False,
        ),
        FastStepEvidence(
            op="_BINARY_OP_INPLACE_ADD_UNICODE",
            source_line=inplace_line,
            helper="PyUnicode_Append",
            exact_operand_assertions=True,
            error_primitive="ERROR_IF",
            preserves_inputs_until_error=False,
            output_arity=1 if inplace_retained else 0,
            guard_exit_primitive="EXIT_IF" if inplace_retained else "DEOPT_IF",
            requires_next_store_fast=True,
            guards_target_local_alias=True,
            closes_left_before_append=True,
            clears_target_local=True,
        ),
    )


def build_unicode_add_construction_report(
    cpython_root: Path,
) -> UnicodeAddConstructionReport:
    session = analyze_cpython(cpython_root)
    paths = {
        "specialize": session.cpython_root / "Python" / "specialize.c",
        "bytecodes": session.cpython_root / "Python" / "bytecodes.c",
        "ceval": session.cpython_root / "Python" / "ceval.c",
        "abstract": session.cpython_root / "Objects" / "abstract.c",
        "unicode": session.cpython_root / "Objects" / "unicodeobject.c",
    }
    for path in paths.values():
        if not path.is_file():
            raise ExtractionError(f"missing unicode-add source: {path}")
    lexer = session.analyzer.lexer

    def tokens(path: Path, *, prefix_lines: int | None = None) -> list[Any]:
        text = path.read_text()
        if prefix_lines is not None:
            text = "\n".join(text.splitlines()[:prefix_lines]) + "\n"
        return _significant(
            lexer.tokenize(text, filename=str(path)), lexer
        )

    token_sets = {
        "specialize": tokens(paths["specialize"]),
        "bytecodes": tokens(paths["bytecodes"]),
        "abstract": tokens(paths["abstract"]),
        # CPython's generated clinic docstring below the helper functions
        # contains a dollar token that the cases-generator C lexer does not
        # accept. Both helper definitions end before line 12,000; slot tables
        # are checked against the unmodified source text below.
        "unicode": tokens(paths["unicode"], prefix_lines=12000),
    }
    install_body = _render(
        _function_body(token_sets["specialize"], INSTALL_FUNCTION)
    )
    plain_fast, inplace_fast = _fast_steps(token_sets["bytecodes"])
    installation_paths = _installation_paths(cpython_root, install_body)
    effect_index = SourceEffectIndex.build(
        session.cpython_root,
        lexer,
        (
            "Python/bytecodes.c",
            "Python/specialize.c",
            "Python/ceval.c",
            "Objects/abstract.c",
            "Objects/unicodeobject.c",
        ),
    )
    generic_action, generic_uop_regions, generic_edges = (
        effect_index.action_graph("_BINARY_OP", max_call_depth=0)
    )
    del generic_action
    dispatch_regions = tuple(
        region for region in effect_index.regions
        if region.region_kind == "initializer"
        and any(
            effect.kind == "bind"
            and effect.subject in {"NB_ADD", "NB_INPLACE_ADD"}
            for effect in region.effects
        )
    )
    if len({region.semantic_hash for region in dispatch_regions}) != 1:
        raise CacheConstructionError(
            "unicode generic binary dispatch table is missing or ambiguous"
        )
    dispatch_region = sorted(
        dispatch_regions,
        key=lambda region: (
            region.span.source_file,
            region.span.start_line,
            region.source_hash,
        ),
    )[0]

    bindings: list[SourceEvidenceBinding] = []

    def bind_path(
        path: InstallationPath,
        fast_step: FastStepEvidence,
        *,
        selector: str,
        generic_helper: str,
    ) -> InstallationPath:
        helper_regions = tuple(
            region for region in effect_index.regions
            if region.region_kind == "function"
            and region.provenance_name == generic_helper
        )
        if len({region.semantic_hash for region in helper_regions}) != 1:
            raise CacheConstructionError(
                f"unicode generic helper {generic_helper} is missing or ambiguous"
            )
        helper_region = sorted(
            helper_regions,
            key=lambda region: (
                region.span.source_file,
                region.span.start_line,
                region.source_hash,
            ),
        )[0]
        unknown_subjects = {
            effect.subject
            for effect in helper_region.effects
            if effect.kind in {"call", "compose"}
            and effect.atomic_contract_id is None
            and effect.semantic_subject != "source-local-call"
        }
        expected_unknown = (
            {"BINARY_OP1", "NB_SLOT", "m -> sq_concat"}
            if selector == "NB_ADD"
            else {"BINARY_IOP1", "NB_SLOT", "func"}
        )
        if unknown_subjects != expected_unknown:
            raise CacheConstructionError(
                "unicode generic slot-dispatch frontier changed: "
                + repr(sorted(unknown_subjects))
            )
        selector_effects = tuple(
            effect for effect in dispatch_region.effects
            if effect.kind == "bind" and effect.subject == selector
        )
        if len(selector_effects) != 1:
            raise CacheConstructionError(
                f"unicode generic selector {selector} is missing or ambiguous"
            )
        generic_regions = tuple(dict.fromkeys((
            *generic_uop_regions, dispatch_region, helper_region,
        )))
        generic_capability = f"unicode-generic-route:{selector.lower()}"
        generic_binding = effect_index.bind_regions(
            generic_capability,
            generic_regions,
            selected_effects=(
                *((region, effect) for region in generic_uop_regions
                  for effect in region.effects),
                (dispatch_region, selector_effects[0]),
                *((helper_region, effect) for effect in helper_region.effects),
            ),
            call_edges=generic_edges,
            reject_unknown_calls=False,
        )
        _action, action_regions, action_edges = effect_index.action_graph(
            path.target, max_call_depth=1
        )
        action_capability = f"unicode-action:{fast_step.helper.lower()}"
        action_binding = effect_index.bind_regions(
            action_capability,
            action_regions,
            selected_effects=tuple(
                (region, effect)
                for region in action_regions for effect in region.effects
            ),
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        installer = effect_index.installing(path.target)
        installs = tuple(
            effect for effect in installer.effects
            if effect.kind == "install" and effect.value == path.target
        )
        if len(installs) != 1:
            raise CacheConstructionError(
                f"unicode installer effect for {path.target} is ambiguous"
            )
        route_capability = f"unicode-install-route:{selector.lower()}"
        route_binding = effect_index.bind_regions(
            route_capability,
            (installer,),
            selected_effects=((installer, installs[0]),),
            reject_unknown_calls=True,
        )
        bindings.extend((generic_binding, action_binding, route_binding))
        atomic_contracts = tuple(sorted({
            effect.atomic_contract_id
            for region in (*generic_regions, *action_regions)
            for effect in region.effects
            if effect.atomic_contract_id is not None
        } | {"generic-slot-dispatch-frontier"}))
        return InstallationPath(
            target=path.target,
            source_line=path.source_line,
            switch_cases=path.switch_cases,
            branch_facts=path.branch_facts,
            generic_binding_capability=generic_capability,
            action_binding_capability=action_capability,
            route_binding_capability=route_capability,
            atomic_contract_ids=atomic_contracts,
        )

    bound_paths = (
        bind_path(
            next(path for path in installation_paths if path.target == PLAIN_TARGET),
            plain_fast,
            selector="NB_ADD",
            generic_helper="PyNumber_Add",
        ),
        bind_path(
            next(path for path in installation_paths if path.target == INPLACE_TARGET),
            inplace_fast,
            selector="NB_INPLACE_ADD",
            generic_helper="PyNumber_InPlaceAdd",
        ),
    )
    return UnicodeAddConstructionReport(
        schema_version=UNICODE_ADD_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file="Python/specialize.c",
        installation_function=INSTALL_FUNCTION,
        installation_paths=bound_paths,
        generic_protocol=_generic_protocol(
            token_sets["bytecodes"],
            token_sets["abstract"],
            paths["ceval"].read_text(),
        ),
        unicode_helpers=_unicode_helpers(
            token_sets["unicode"], paths["unicode"].read_text()
        ),
        plain_fast_step=plain_fast,
        inplace_fast_step=inplace_fast,
        remaining_trusted_contracts=(
            "PyUnicode_Concat and PyUnicode_Append return the modeled character concatenation or the modeled Python exception",
            "after the installer-certified STORE_FAST, PyUnicode_Append's resize/allocation choices preserve observable value and alias behavior in the current ownership abstraction",
            "reference counting details, free-threaded interference, tracing, profiling, Tier 2/JIT, and signals are outside the current profile",
        ),
        source_effect_bindings=tuple(bindings),
    )
