from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import IteratorVariantSpec, TEMPLATE_SCHEMA_VERSION, TemplateSpec


def _slot(*, peek: bool = False, used: bool = True) -> NormalizedSlot:
    return NormalizedSlot("", peek, used)


def _skip() -> NormalizedPart:
    return NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)


def _uop(
    role: str,
    annotations: tuple[str, ...] = (),
    inputs: tuple[NormalizedSlot, ...] = (),
    outputs: tuple[NormalizedSlot, ...] = (),
) -> NormalizedPart:
    return NormalizedPart("uop", role, annotations, inputs, outputs, (), None)


_ONE_PEEK = (_slot(peek=True),)
_ONE_OUTPUT = (_slot(),)
_TWO_PEEK = (_slot(peek=True), _slot(peek=True))
_TWO_PEEK_SECOND_UNUSED = (_slot(peek=True), _slot(peek=True, used=False))
_THREE_OUTPUT = (_slot(peek=True), _slot(peek=True), _slot())
_THREE_OUTPUT_SECOND_UNUSED = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot(),
)


GET_ITER_SELF = IteratorVariantSpec(
    variant_id="self-iterator-null-marker",
    rocq_kind="IterSelf",
    construction_kind="ordered-get-iter-construction",
    installation_invariant="virtual-selector-false+self-iterator-selector-true",
    producer_consumer_protocol="generic-virtual-before-self+null-marker",
    stability_protocol="runtime-self-slot+source-negative-virtual-slot+type-slot-stability",
    execution_protocol="same-iterable+null-marker",
    guard_predicates=(None,),
    guard_conditions=("tp -> tp_iter != PyObject_SelfIter",),
    guard_semantic_kinds=("self-iterator-slot",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((0,),),
    guard_physical_offsets=(("0",),),
    action_kind="macro",
    action_input_arity=1,
    action_output_arity=1,
    action_features=("iterator-null-marker",),
    runtime_effects=(),
    part_protocol="record-type+cache-skip+self-slot-guard+null-marker",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)

GET_ITER_VIRTUAL = IteratorVariantSpec(
    variant_id="virtual-iteritem-tagged-zero",
    rocq_kind="IterVirtual",
    construction_kind="ordered-get-iter-construction",
    installation_invariant="virtual-iteritem-first-selector",
    producer_consumer_protocol="generic-virtual-first+tagged-zero-marker",
    stability_protocol="runtime-iteritem-slot+type-slot-stability",
    execution_protocol="same-iterable+tagged-zero-marker",
    guard_predicates=(None,),
    guard_conditions=("tp -> _tp_iteritem == NULL",),
    guard_semantic_kinds=("virtual-iteritem-slot",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((0,),),
    guard_physical_offsets=(("0",),),
    action_kind="macro",
    action_input_arity=1,
    action_output_arity=1,
    action_features=("iterator-tagged-zero-marker",),
    runtime_effects=(),
    part_protocol="record-type+cache-skip+iteritem-slot-guard+tagged-zero",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)

FOR_ITER_LIST = IteratorVariantSpec(
    variant_id="tagged-list-direct-step",
    rocq_kind="IterList",
    construction_kind="ordered-for-iter-construction",
    installation_invariant="tagged-marker+iteritem-slot+exact-list-selector",
    producer_consumer_protocol="get-iter-tagged-marker+generic-virtual-next",
    stability_protocol="runtime-exact-list+tagged-index+gil-or-retry",
    execution_protocol="direct-list-item+index-update+exhaustion-transfer",
    guard_predicates=(None, None),
    guard_conditions=("Py_TYPE ( iter_o ) != & PyList_Type", "result < 0"),
    guard_semantic_kinds=("exact-list-iterator", "list-read-retry"),
    guard_exit_kinds=("EXIT_IF", "DEOPT_IF"),
    guard_offsets=((1, 0), (1, 0)),
    guard_physical_offsets=(("1", "0"), ("1", "0")),
    action_kind="macro",
    action_input_arity=2,
    action_output_arity=3,
    action_features=(
        "list-size", "list-get-item", "new-stackrefs",
        "iterator-tagged-index-assert", "iterator-tagged-index-update",
        "iterator-exhaustion-transfer", "iterator-list-nolock-read",
    ),
    runtime_effects=(),
    part_protocol="cache-skip+list-check+list-exhaustion+list-next",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "free_threaded_retry"),
        ("guard", "DEOPT_IF", "specialization_guard"),
    ),
)

FOR_ITER_TUPLE = IteratorVariantSpec(
    variant_id="tagged-tuple-direct-step",
    rocq_kind="IterTuple",
    construction_kind="ordered-for-iter-construction",
    installation_invariant="tagged-marker+iteritem-slot+list-selector-false+exact-tuple-selector",
    producer_consumer_protocol="get-iter-tagged-marker+generic-virtual-next",
    stability_protocol="runtime-exact-tuple+tagged-index",
    execution_protocol="direct-tuple-item+index-update+exhaustion-transfer",
    guard_predicates=(None,),
    guard_conditions=("Py_TYPE ( iter_o ) != & PyTuple_Type",),
    guard_semantic_kinds=("exact-tuple-iterator",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((1, 0),),
    guard_physical_offsets=(("1", "0"),),
    action_kind="macro",
    action_input_arity=2,
    action_output_arity=3,
    action_features=(
        "tuple-size", "tuple-get-item", "new-stackrefs",
        "iterator-tagged-index-assert", "iterator-tagged-index-update",
        "iterator-exhaustion-transfer",
    ),
    runtime_effects=(),
    part_protocol="cache-skip+tuple-check+tuple-exhaustion+tuple-next",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)

FOR_ITER_RANGE = IteratorVariantSpec(
    variant_id="null-range-direct-step",
    rocq_kind="IterRange",
    construction_kind="ordered-for-iter-construction",
    installation_invariant="null-marker+exact-range-selector",
    producer_consumer_protocol="get-iter-null-marker+generic-tp-iternext",
    stability_protocol="runtime-exact-range+unique-reference-when-free-threaded",
    execution_protocol="direct-range-state-update+boxing+exhaustion-transfer",
    guard_predicates=(None, "_PyObject_IsUniquelyReferenced"),
    guard_conditions=("Py_TYPE ( r ) != & PyRangeIter_Type", None),
    guard_semantic_kinds=("exact-range-iterator", "unique-range-reference"),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((1,), (1,)),
    guard_physical_offsets=(("1",), ("1",)),
    action_kind="macro",
    action_input_arity=2,
    action_output_arity=3,
    action_features=(
        "iterator-exhaustion-transfer", "iterator-range-state-update",
        "iterator-range-box-int",
    ),
    runtime_effects=(("auxiliary", "ERROR_IF", "python_exception"),),
    part_protocol="cache-skip+range-check+range-exhaustion+range-next",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
)

FOR_ITER_GEN = IteratorVariantSpec(
    variant_id="null-generator-frame-step",
    rocq_kind="IterGen",
    construction_kind="ordered-for-iter-construction",
    installation_invariant="null-marker+range-selector-false+exact-generator-selector+short-oparg",
    producer_consumer_protocol="get-iter-null-marker+generic-generator-tp-iternext",
    stability_protocol="runtime-no-pep523+exact-generator+execution-claim",
    execution_protocol="generator-frame-push+exception-link+return-offset+recursion-accounting",
    guard_predicates=(None, None, "gen_try_set_executing"),
    guard_conditions=("IS_PEP523_HOOKED ( tstate )", "Py_TYPE ( gen ) != & PyGen_Type", None),
    guard_semantic_kinds=("no-pep523-hook", "exact-generator", "generator-execution-claim"),
    guard_exit_kinds=("DEOPT_IF", "EXIT_IF", "EXIT_IF"),
    guard_offsets=((), (1,), (1,)),
    guard_physical_offsets=((), ("1",), ("1",)),
    action_kind="macro",
    action_input_arity=2,
    action_output_arity=0,
    action_features=(
        "frame-sync-stack", "frame-switch-current",
        "iterator-generator-frame", "iterator-generator-exc-state",
        "iterator-return-offset", "iterator-recursion-decrement",
    ),
    runtime_effects=(),
    part_protocol="record-generator+cache-skip+pep523-guard+generator-frame+frame-push",
    exit_protocol=(
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
)

FOR_ITER_VIRTUAL = IteratorVariantSpec(
    variant_id="tagged-virtual-iteritem-step",
    rocq_kind="IterVirtual",
    construction_kind="ordered-for-iter-construction",
    installation_invariant="non-null-tagged-marker-fallback-selector",
    producer_consumer_protocol="get-iter-tagged-marker+generic-virtual-next",
    stability_protocol="runtime-non-null-marker+iteritem-slot-stability",
    execution_protocol="virtual-iteritem+index-update+error-or-exhaustion-transfer",
    guard_predicates=(None,),
    guard_conditions=("PyStackRef_IsNull ( null_or_index )",),
    guard_semantic_kinds=("non-null-iterator-marker",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((0,),),
    guard_physical_offsets=(("0",),),
    action_kind="uop",
    action_input_arity=2,
    action_output_arity=3,
    action_features=(
        "iterator-tagged-index-set", "iterator-exhaustion-transfer",
        "iterator-virtual-iteritem",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol="cache-skip+non-null-marker-guard+virtual-next",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)


_PARTS = {
    GET_ITER_SELF.variant_id: (
        _uop("auxiliary", ("tier2",), _ONE_PEEK, _ONE_PEEK),
        _skip(),
        _uop("guard:0", (), _ONE_PEEK, _ONE_PEEK),
        _uop("auxiliary", ("pure",), (), _ONE_OUTPUT),
    ),
    GET_ITER_VIRTUAL.variant_id: (
        _uop("auxiliary", ("tier2",), _ONE_PEEK, _ONE_PEEK),
        _skip(),
        _uop("guard:0", (), _ONE_PEEK, _ONE_PEEK),
        _uop("auxiliary", (), (), _ONE_OUTPUT),
    ),
    FOR_ITER_LIST.variant_id: (
        _skip(),
        _uop("guard:1,0", (), _TWO_PEEK, _TWO_PEEK),
        _uop("auxiliary", ("replaced",), _TWO_PEEK, _TWO_PEEK),
        _uop("guard:1,0", ("replaced",), _TWO_PEEK, _THREE_OUTPUT),
    ),
    FOR_ITER_TUPLE.variant_id: (
        _skip(),
        _uop("guard:1,0", (), _TWO_PEEK, _TWO_PEEK),
        _uop("auxiliary", ("replaced",), _TWO_PEEK, _TWO_PEEK),
        _uop("auxiliary", (), _TWO_PEEK, _THREE_OUTPUT),
    ),
    FOR_ITER_RANGE.variant_id: (
        _skip(),
        _uop("guard:1", (), _TWO_PEEK_SECOND_UNUSED, _TWO_PEEK_SECOND_UNUSED),
        _uop("auxiliary", ("replaced",), _TWO_PEEK_SECOND_UNUSED, _TWO_PEEK_SECOND_UNUSED),
        _uop("auxiliary", (), _TWO_PEEK_SECOND_UNUSED, _THREE_OUTPUT_SECOND_UNUSED),
    ),
    FOR_ITER_GEN.variant_id: (
        _uop("auxiliary", ("tier2",), _TWO_PEEK_SECOND_UNUSED, _TWO_PEEK_SECOND_UNUSED),
        _skip(),
        _uop("guard:"),
        _uop("guard:1", (), _TWO_PEEK_SECOND_UNUSED, _THREE_OUTPUT_SECOND_UNUSED),
        _uop("cleanup-pop", (), (_slot(),), ()),
    ),
    FOR_ITER_VIRTUAL.variant_id: (
        _skip(),
        _uop("guard:0", (), _ONE_PEEK, _ONE_PEEK),
        _uop("action", ("replaced",), _TWO_PEEK, _THREE_OUTPUT),
    ),
}


GET_ITER_ORDERED = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="iterator.get-iter-ordered-marker.v1",
    family="GET_ITER",
    value_domain="iterable-type-slots-and-marker",
    semantic_boundary="expanded-macro",
    action_kind="macro",
    guard_predicate="$ordered-get-iter-route",
    operations=("ordered-get-iter-dispatch",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="iterator-get-iter-ordered-marker",
    specificity=220,
    requires_installation_evidence=True,
    iterator_variants=(GET_ITER_SELF, GET_ITER_VIRTUAL),
)

FOR_ITER_ORDERED = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="iterator.for-iter-tagged-dispatch.v1",
    family="FOR_ITER",
    value_domain="iterator-marker-index-and-control-state",
    semantic_boundary="$direct-or-expanded",
    action_kind="$direct-or-expanded",
    guard_predicate="$ordered-for-iter-route",
    operations=(
        "tagged-marker-iteration-dispatch",
        "iterator-object-tp-iternext-dispatch",
    ),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="iterator-for-iter-tagged-dispatch",
    specificity=220,
    requires_installation_evidence=True,
    iterator_variants=(
        FOR_ITER_LIST,
        FOR_ITER_TUPLE,
        FOR_ITER_RANGE,
        FOR_ITER_GEN,
        FOR_ITER_VIRTUAL,
    ),
)

ITERATOR_TEMPLATES = (GET_ITER_ORDERED, FOR_ITER_ORDERED)


def resolve_iterator_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> IteratorVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.iterator_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_iterator(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != template.family or rule.deopt_target != template.family:
        return False, "iterator family/deopt target changed"
    if rule.generic_operation not in template.operations:
        return False, "generic iterator dispatch evidence is missing"
    variant = resolve_iterator_variant(template, rule)
    if variant is None:
        return False, "iterator construction variant is missing"
    direct_object_protocol = (
        template is FOR_ITER_ORDERED
        and rule.generic_operation == "iterator-object-tp-iternext-dispatch"
        and rule.construction_producer_consumer_protocol
        == "iterator-object-state+generic-tp-iternext"
        and rule.construction_installation_invariant.startswith("iterator-object+exact-")
        and rule.construction_stability_protocol.endswith("-iterator-object")
    )
    if (
        rule.construction_kind != variant.construction_kind
        or (
            not direct_object_protocol
            and rule.construction_installation_invariant != variant.installation_invariant
        )
        or (
            not direct_object_protocol
            and rule.construction_producer_consumer_protocol != variant.producer_consumer_protocol
        )
        or (
            not direct_object_protocol
            and rule.construction_stability_protocol != variant.stability_protocol
        )
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "iterator construction protocol changed"
    expected_boundary = (
        "expanded-macro" if variant.action_kind == "macro" else "direct-uop"
    )
    direct_requirements = {
        "IterList": ((1, 2), {"list-size", "list-get-item", "iterator-exhaustion-transfer"}),
        "IterTuple": ((1, 2), {"tuple-size", "tuple-get-item", "iterator-exhaustion-transfer"}),
        "IterRange": ((1, 2), {"iterator-range-state-update", "iterator-range-box-int", "iterator-exhaustion-transfer"}),
        "IterGen": ((0, 0), {"frame-sync-stack", "frame-switch-current", "iterator-generator-frame", "iterator-return-offset"}),
    }
    direct_action_ok = False
    if direct_object_protocol and variant.rocq_kind in direct_requirements:
        arities, features = direct_requirements[variant.rocq_kind]
        direct_action_ok = (
            rule.action.kind == "macro"
            and rule.action.semantic_boundary == "expanded-macro"
            and (rule.action.input_arity, rule.action.output_arity) == arities
            and features.issubset(set(rule.action.semantic_features))
            and rule.action.semantic_operation is None
            and rule.action.helper is None
        )
    if (
        rule.action.kind != variant.action_kind
        or rule.action.semantic_boundary != expected_boundary
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ) and not direct_action_ok:
        return False, "iterator action/control effects changed"
    if direct_object_protocol:
        guard_conditions = tuple(g.condition or "" for g in rule.guards)
        kind_marker = {
            "IterList": "PyListIter_Type",
            "IterTuple": "PyTupleIter_Type",
            "IterRange": "PyRangeIter_Type",
            "IterGen": "PyGen_Type",
        }[variant.rocq_kind]
        if not any(kind_marker in condition for condition in guard_conditions):
            return False, "iterator-object type guard changed"
        if any(
            guard.exit_kind not in {"EXIT_IF", "DEOPT_IF"}
            for guard in rule.guards
        ):
            return False, "iterator-object guard exit changed"
    elif tuple(g.predicate for g in rule.guards) != variant.guard_predicates:
        return False, "iterator guard predicates changed"
    if not direct_object_protocol and tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "iterator guard conditions changed"
    if not direct_object_protocol and tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "iterator guard semantics changed"
    if not direct_object_protocol and tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "iterator guard exits changed"
    if not direct_object_protocol and tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "iterator logical guard offsets changed"
    if not direct_object_protocol and tuple(g.physical_offsets for g in rule.guards) != variant.guard_physical_offsets:
        return False, "iterator physical guard offsets changed"
    if rule.parts != _PARTS[variant.variant_id]:
        direct_parts_ok = (
            direct_object_protocol
            and len(rule.parts) == 4
            and rule.parts[0].kind == "skip"
            and all(part.kind == "uop" for part in rule.parts[1:])
        )
        if not direct_parts_ok:
            return False, "iterator stack/control part protocol changed"
    actual_exits = tuple(
        (e.role, e.exit_kind, e.classification) for e in rule.exits
    )
    if actual_exits != variant.exit_protocol and not (
        direct_object_protocol
        and actual_exits
        and all(
            role == "guard"
            and exit_kind in {"EXIT_IF", "DEOPT_IF"}
            and classification in {"specialization_guard", "free_threaded_retry"}
            for role, exit_kind, classification in actual_exits
        )
    ):
        return False, "iterator exit protocol changed"
    if tuple((e.role, e.primitive, e.classification) for e in rule.runtime_effects) != variant.runtime_effects:
        return False, "iterator exception effect changed"
    return True, "matched"
