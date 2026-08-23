from __future__ import annotations

from ..ir import SpecializationRule
from .evidence import (
    ComparisonEvidence,
    GenericOperationEvidence,
    ConstructionEvidence,
    TruthinessEvidence,
    UnpackSequenceEvidence,
    SubscriptEvidence,
)
from .families.exact_sequence import match_exact_sequence
from .families.exact_comparison import (
    match_consuming_exact_comparison,
    match_exact_comparison,
    resolve_comparison_variant,
)
from .families.direct_subscript import (
    match_direct_subscript,
    resolve_subscript_variant,
)
from .families.hybrid_getitem import (
    match_hybrid_getitem,
    resolve_getitem_variant,
)
from .families.load_global import (
    match_load_global,
    resolve_load_global_variant,
)
from .families.load_attr import match_load_attr, resolve_load_attr_variant
from .families.load_attr_callable import (
    match_load_attr_callable,
    resolve_load_attr_callable_variant,
)
from .families.load_attr_method import (
    match_load_attr_method,
    resolve_load_attr_method_variant,
)
from .families.load_attr_class import (
    match_load_attr_class,
    resolve_load_attr_class_variant,
)
from .families.store_attr import match_store_attr, resolve_store_attr_variant
from .families.store_subscr import (
    match_store_subscr,
    resolve_store_subscr_variant,
)
from .families.contains_op import (
    match_contains_op,
    resolve_contains_op_variant,
)
from .families.unicode_add import (
    match_unicode_add,
    resolve_unicode_add_variant,
)
from .families.binary_extend import (
    match_binary_extend,
    resolve_binary_extend_variant,
)
from .families.to_bool_always_true import (
    match_always_true,
    resolve_always_true_variant,
)
from .families.load_super_attr import (
    match_load_super_attr,
    resolve_load_super_attr_variant,
)
from .families.load_const import (
    match_load_const,
    resolve_load_const_variant,
)
from .families.call_frame import (
    match_call_frame,
    resolve_call_frame_variant,
)
from .families.call_extended import (
    match_call_extended,
    resolve_call_extended_variant,
)
from .families.call_non_python import (
    match_call_non_python,
    resolve_call_non_python_variant,
)
from .families.call_builtin import (
    match_call_builtin,
    resolve_call_builtin_variant,
)
from .families.call_method_descriptor import (
    match_call_method_descriptor,
    resolve_call_method_descriptor_variant,
)
from .families.call_fixed_purpose import (
    match_call_fixed_purpose,
    resolve_call_fixed_purpose_variant,
)
from .families.call_alloc_init import (
    match_call_alloc_init,
    resolve_call_alloc_init_variant,
)
from .families.control_transfer import (
    match_control_transfer,
    resolve_control_transfer_variant,
)
from .families.send import match_send, resolve_send_variant
from .families.iterator import match_iterator, resolve_iterator_variant
from .families.pure_binary import match_pure_binary
from .families.truthiness import (
    match_exact_truthiness,
    resolve_truthiness_composition,
)
from .normalize import NormalizedRule, normalize_rule
from .registry import registered_extraction_adapters
from .schema import (
    MatchResult,
    MatchStatus,
    ExtractionAdapterCandidate,
    ExtractionAdapterRejection,
    ExtractionAdapterSpec,
)


def _bindings(adapter: ExtractionAdapterSpec, rule: NormalizedRule) -> tuple[tuple[str, str], ...]:
    truth_composition = (
        resolve_truthiness_composition(rule)
        if adapter.rocq_renderer == "truthiness-exact-value"
        else None
    )
    comparison_variant = (
        resolve_comparison_variant(adapter, rule)
        if adapter.rocq_renderer
        in {
            "comparison-exact-value",
            "comparison-exact-value-consuming",
        }
        else None
    )
    subscript_variant = (
        resolve_subscript_variant(adapter, rule)
        if adapter.rocq_renderer == "subscript-direct"
        else None
    )
    getitem_variant = (
        resolve_getitem_variant(adapter, rule)
        if adapter.rocq_renderer == "subscript-hybrid-getitem"
        else None
    )
    load_global_variant = (
        resolve_load_global_variant(adapter, rule)
        if adapter.rocq_renderer == "load-global-ordered-cache"
        else None
    )
    load_attr_variant = (
        resolve_load_attr_variant(adapter, rule)
        if adapter.rocq_renderer == "load-attr-versioned-cache"
        else None
    )
    load_attr_callable_variant = (
        resolve_load_attr_callable_variant(adapter, rule)
        if adapter.rocq_renderer == "load-attr-callable-frame"
        else None
    )
    load_attr_method_variant = (
        resolve_load_attr_method_variant(adapter, rule)
        if adapter.rocq_renderer == "load-attr-method-descriptor-cache"
        else None
    )
    load_attr_class_variant = (
        resolve_load_attr_class_variant(adapter, rule)
        if adapter.rocq_renderer == "load-attr-class-descriptor-cache"
        else None
    )
    store_attr_variant = (
        resolve_store_attr_variant(adapter, rule)
        if adapter.rocq_renderer == "store-attr-versioned-mutation"
        else None
    )
    store_subscr_variant = (
        resolve_store_subscr_variant(adapter, rule)
        if adapter.rocq_renderer == "store-subscr-direct-mutation"
        else None
    )
    contains_op_variant = (
        resolve_contains_op_variant(adapter, rule)
        if adapter.rocq_renderer == "contains-op-exact-container"
        else None
    )
    unicode_add_variant = (
        resolve_unicode_add_variant(adapter, rule)
        if adapter.rocq_renderer == "unicode-add-exact"
        else None
    )
    binary_extend_variant = (
        resolve_binary_extend_variant(adapter, rule)
        if adapter.rocq_renderer == "binary-extend-descriptor-dispatch"
        else None
    )
    always_true_variant = (
        resolve_always_true_variant(adapter, rule)
        if adapter.rocq_renderer == "truthiness-type-version-always-true"
        else None
    )
    load_super_attr_variant = (
        resolve_load_super_attr_variant(adapter, rule)
        if adapter.rocq_renderer == "load-super-attr-compiler-context"
        else None
    )
    load_const_variant = (
        resolve_load_const_variant(adapter, rule)
        if adapter.rocq_renderer == "load-const-producer-selected-stackref"
        else None
    )
    call_frame_variant = (
        resolve_call_frame_variant(adapter, rule)
        if adapter.rocq_renderer == "call-python-function-frame"
        else None
    )
    call_extended_variant = (
        resolve_call_extended_variant(adapter, rule)
        if adapter.rocq_renderer in {
            "call-keyword-python-frame",
            "call-missing-recursion-witness",
            "call-keyword-non-python-vectorcall",
            "call-extended-python-frame",
            "call-extended-non-python-direct",
        }
        else None
    )
    call_non_python_variant = (
        resolve_call_non_python_variant(adapter, rule)
        if adapter.rocq_renderer == "call-non-python-general-vectorcall"
        else None
    )
    call_builtin_variant = (
        resolve_call_builtin_variant(adapter, rule)
        if adapter.rocq_renderer == "call-exact-cfunction-fastcall"
        else None
    )
    call_method_descriptor_variant = (
        resolve_call_method_descriptor_variant(adapter, rule)
        if adapter.rocq_renderer == "call-exact-method-descriptor"
        else None
    )
    call_fixed_purpose_variant = (
        resolve_call_fixed_purpose_variant(adapter, rule)
        if adapter.rocq_renderer in {
            "call-exact-builtin-class-one-arg",
            "call-fixed-purpose-native-one-arg",
            "call-fixed-purpose-observable",
        }
        else None
    )
    call_alloc_init_variant = (
        resolve_call_alloc_init_variant(adapter, rule)
        if adapter.rocq_renderer == "call-alloc-init-frame-entry"
        else None
    )
    control_transfer_variant = (
        resolve_control_transfer_variant(adapter, rule)
        if adapter.rocq_renderer in {
            "control-backward-transfer",
            "control-resume-check",
        }
        else None
    )
    send_variant = (
        resolve_send_variant(adapter, rule)
        if adapter.rocq_renderer == "send-ordered-dispatch"
        else None
    )
    iterator_variant = (
        resolve_iterator_variant(adapter, rule)
        if adapter.rocq_renderer in {
            "iterator-get-iter-ordered-marker",
            "iterator-for-iter-tagged-dispatch",
        }
        else None
    )
    value_domain = adapter.value_domain
    if truth_composition is not None:
        value_domain = truth_composition.guard_domain
    elif comparison_variant is not None:
        value_domain = comparison_variant.value_domain
    elif subscript_variant is not None:
        value_domain = subscript_variant.value_domain
    values = [
        ("family", rule.family),
        ("value_domain", value_domain),
        ("semantic_boundary", rule.action.semantic_boundary),
        ("operation", rule.action.semantic_operation or ""),
        ("generic_operation", rule.generic_operation or ""),
    ]
    if rule.action.helper is not None:
        values.append(("helper", rule.action.helper))
    if rule.sequence_container is not None:
        values.extend(
            (
                ("sequence_container", rule.sequence_container),
                ("sequence_arity_mode", rule.sequence_arity_mode or ""),
                (
                    "sequence_fixed_arity",
                    "" if rule.sequence_fixed_arity is None else str(rule.sequence_fixed_arity),
                ),
            )
        )
    if truth_composition is not None:
        values.extend(
            (
                ("installed_domain", truth_composition.installed_domain or ""),
                ("truth_kind", truth_composition.rocq_kind),
                ("truth_action_semantic", truth_composition.action.semantic_id),
                ("truth_stack_protocol", truth_composition.stack.protocol),
                (
                    "truth_component_sha256",
                    truth_composition.semantic_sha256,
                ),
            )
        )
    if comparison_variant is not None:
        values.extend(
            (
                ("comparison_kind", comparison_variant.rocq_kind),
                (
                    "selector_invariant",
                    comparison_variant.selector_invariant,
                ),
            )
        )
    if subscript_variant is not None:
        values.extend(
            (
                ("subscript_variant", subscript_variant.variant_id),
                ("subscript_kind", subscript_variant.model_kind),
            )
        )
    if getitem_variant is not None:
        values.extend(
            (
                ("getitem_variant", getitem_variant.variant_id),
                (
                    "installation_invariant",
                    getitem_variant.installation_invariant,
                ),
                ("cache_protocol", getitem_variant.cache_protocol),
                (
                    "invalidation_protocol",
                    getitem_variant.invalidation_protocol,
                ),
                ("frame_protocol", getitem_variant.frame_protocol),
            )
        )
    if load_global_variant is not None:
        values.extend(
            (
                ("load_global_variant", load_global_variant.variant_id),
                ("load_global_kind", load_global_variant.rocq_kind),
                (
                    "installation_invariant",
                    load_global_variant.installation_invariant,
                ),
                ("cache_protocol", load_global_variant.cache_protocol),
                ("stability_protocol", load_global_variant.stability_protocol),
                ("execution_protocol", load_global_variant.execution_protocol),
            )
        )
    if load_attr_variant is not None:
        values.extend(
            (
                ("load_attr_variant", load_attr_variant.variant_id),
                ("load_attr_kind", load_attr_variant.rocq_kind),
                (
                    "installation_invariant",
                    load_attr_variant.installation_invariant,
                ),
                ("cache_protocol", load_attr_variant.cache_protocol),
                ("stability_protocol", load_attr_variant.stability_protocol),
                ("execution_protocol", load_attr_variant.execution_protocol),
                ("part_protocol", load_attr_variant.part_protocol),
            )
        )
    if load_attr_callable_variant is not None:
        values.extend(
            (
                (
                    "load_attr_callable_variant",
                    load_attr_callable_variant.variant_id,
                ),
                ("load_attr_callable_kind", load_attr_callable_variant.rocq_kind),
                (
                    "installation_invariant",
                    load_attr_callable_variant.installation_invariant,
                ),
                ("cache_protocol", load_attr_callable_variant.cache_protocol),
                (
                    "stability_protocol",
                    load_attr_callable_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    load_attr_callable_variant.execution_protocol,
                ),
                ("part_protocol", load_attr_callable_variant.part_protocol),
            )
        )
    if load_attr_method_variant is not None:
        values.extend(
            (
                ("load_attr_method_variant", load_attr_method_variant.variant_id),
                ("load_attr_method_kind", load_attr_method_variant.rocq_kind),
                (
                    "installation_invariant",
                    load_attr_method_variant.installation_invariant,
                ),
                ("cache_protocol", load_attr_method_variant.cache_protocol),
                (
                    "stability_protocol",
                    load_attr_method_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    load_attr_method_variant.execution_protocol,
                ),
                ("part_protocol", load_attr_method_variant.part_protocol),
            )
        )
    if load_attr_class_variant is not None:
        values.extend(
            (
                ("load_attr_class_variant", load_attr_class_variant.variant_id),
                ("load_attr_class_kind", load_attr_class_variant.rocq_kind),
                (
                    "installation_invariant",
                    load_attr_class_variant.installation_invariant,
                ),
                ("cache_protocol", load_attr_class_variant.cache_protocol),
                (
                    "stability_protocol",
                    load_attr_class_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    load_attr_class_variant.execution_protocol,
                ),
                ("part_protocol", load_attr_class_variant.part_protocol),
            )
        )
    if store_attr_variant is not None:
        values.extend(
            (
                ("store_attr_variant", store_attr_variant.variant_id),
                ("store_attr_kind", store_attr_variant.rocq_kind),
                (
                    "installation_invariant",
                    store_attr_variant.installation_invariant,
                ),
                ("cache_protocol", store_attr_variant.cache_protocol),
                (
                    "stability_protocol",
                    store_attr_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    store_attr_variant.execution_protocol,
                ),
                ("part_protocol", store_attr_variant.part_protocol),
            )
        )
    if store_subscr_variant is not None:
        values.extend(
            (
                ("store_subscr_variant", store_subscr_variant.variant_id),
                ("store_subscr_kind", store_subscr_variant.rocq_kind),
                (
                    "installation_invariant",
                    store_subscr_variant.installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    store_subscr_variant.producer_consumer_protocol,
                ),
                (
                    "stability_protocol",
                    store_subscr_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    store_subscr_variant.execution_protocol,
                ),
                ("part_protocol", store_subscr_variant.part_protocol),
            )
        )
    if contains_op_variant is not None:
        values.extend(
            (
                ("contains_op_variant", contains_op_variant.variant_id),
                ("contains_op_kind", contains_op_variant.rocq_kind),
                (
                    "installation_invariant",
                    contains_op_variant.installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    contains_op_variant.producer_consumer_protocol,
                ),
                (
                    "stability_protocol",
                    contains_op_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    contains_op_variant.execution_protocol,
                ),
                ("part_protocol", contains_op_variant.part_protocol),
            )
        )
    if unicode_add_variant is not None:
        values.extend(
            (
                ("unicode_add_variant", unicode_add_variant.variant_id),
                ("unicode_add_kind", unicode_add_variant.rocq_kind),
                (
                    "installation_invariant",
                    unicode_add_variant.installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    unicode_add_variant.producer_consumer_protocol,
                ),
                (
                    "stability_protocol",
                    unicode_add_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    unicode_add_variant.execution_protocol,
                ),
                ("part_protocol", unicode_add_variant.part_protocol),
            )
        )
    if binary_extend_variant is not None:
        values.extend(
            (
                ("binary_extend_variant", binary_extend_variant.variant_id),
                ("binary_extend_kind", binary_extend_variant.rocq_kind),
                (
                    "descriptor_table_sha256",
                    binary_extend_variant.descriptor_table_sha256,
                ),
                (
                    "installation_invariant",
                    binary_extend_variant.installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    binary_extend_variant.producer_consumer_protocol,
                ),
                (
                    "stability_protocol",
                    binary_extend_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    binary_extend_variant.execution_protocol,
                ),
                ("part_protocol", binary_extend_variant.part_protocol),
            )
        )
    if always_true_variant is not None:
        values.extend(
            (
                ("always_true_variant", always_true_variant.variant_id),
                ("always_true_kind", always_true_variant.rocq_kind),
                (
                    "installation_invariant",
                    always_true_variant.installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    always_true_variant.producer_consumer_protocol,
                ),
                ("stability_protocol", always_true_variant.stability_protocol),
                ("execution_protocol", always_true_variant.execution_protocol),
                ("part_protocol", always_true_variant.part_protocol),
            )
        )
    if load_super_attr_variant is not None:
        values.extend(
            (
                ("load_super_attr_variant", load_super_attr_variant.variant_id),
                ("load_super_attr_kind", load_super_attr_variant.rocq_kind),
                (
                    "installation_invariant",
                    load_super_attr_variant.installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    load_super_attr_variant.producer_consumer_protocol,
                ),
                ("stability_protocol", load_super_attr_variant.stability_protocol),
                ("execution_protocol", load_super_attr_variant.execution_protocol),
                ("observation_boundary", load_super_attr_variant.observation_boundary),
                ("part_protocol", load_super_attr_variant.part_protocol),
            )
        )
    if load_const_variant is not None:
        values.extend(
            (
                ("load_const_variant", load_const_variant.variant_id),
                ("load_const_kind", load_const_variant.rocq_kind),
                (
                    "installation_invariant",
                    load_const_variant.installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    load_const_variant.producer_consumer_protocol,
                ),
                ("stability_protocol", load_const_variant.stability_protocol),
                ("execution_protocol", load_const_variant.execution_protocol),
                ("part_protocol", load_const_variant.part_protocol),
            )
        )
    if call_frame_variant is not None:
        values.extend(
            (
                ("call_frame_variant", call_frame_variant.variant_id),
                ("call_frame_kind", call_frame_variant.rocq_kind),
                (
                    "installation_invariant",
                    call_frame_variant.installation_invariant,
                ),
                ("cache_protocol", call_frame_variant.cache_protocol),
                ("stability_protocol", call_frame_variant.stability_protocol),
                ("execution_protocol", call_frame_variant.execution_protocol),
                ("part_protocol", call_frame_variant.part_protocol),
            )
        )
    if call_extended_variant is not None:
        values.extend(
            (
                ("call_extended_variant", call_extended_variant.variant_id),
                ("call_extended_kind", call_extended_variant.rocq_kind),
                (
                    "installation_invariant",
                    call_extended_variant.installation_invariant,
                ),
                ("cache_protocol", call_extended_variant.cache_protocol),
                ("stability_protocol", call_extended_variant.stability_protocol),
                ("execution_protocol", call_extended_variant.execution_protocol),
                ("part_protocol", call_extended_variant.part_protocol),
            )
        )
    if call_non_python_variant is not None:
        values.extend(
            (
                (
                    "call_non_python_variant",
                    call_non_python_variant.variant_id,
                ),
                ("call_non_python_kind", call_non_python_variant.rocq_kind),
                (
                    "installation_invariant",
                    call_non_python_variant.installation_invariant,
                ),
                ("cache_protocol", call_non_python_variant.cache_protocol),
                (
                    "stability_protocol",
                    call_non_python_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    call_non_python_variant.execution_protocol,
                ),
                ("part_protocol", call_non_python_variant.part_protocol),
            )
        )
    if call_builtin_variant is not None:
        values.extend(
            (
                ("call_builtin_variant", call_builtin_variant.variant_id),
                ("call_builtin_kind", call_builtin_variant.rocq_kind),
                (
                    "installation_invariant",
                    call_builtin_variant.installation_invariant,
                ),
                ("cache_protocol", call_builtin_variant.cache_protocol),
                (
                    "stability_protocol",
                    call_builtin_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    call_builtin_variant.execution_protocol,
                ),
                ("part_protocol", call_builtin_variant.part_protocol),
            )
        )
    if call_method_descriptor_variant is not None:
        values.extend(
            (
                (
                    "call_method_descriptor_variant",
                    call_method_descriptor_variant.variant_id,
                ),
                (
                    "call_method_descriptor_kind",
                    call_method_descriptor_variant.rocq_kind,
                ),
                (
                    "installation_invariant",
                    call_method_descriptor_variant.installation_invariant,
                ),
                ("cache_protocol", call_method_descriptor_variant.cache_protocol),
                (
                    "stability_protocol",
                    call_method_descriptor_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    call_method_descriptor_variant.execution_protocol,
                ),
                ("part_protocol", call_method_descriptor_variant.part_protocol),
            )
        )
    if call_fixed_purpose_variant is not None:
        values.extend(
            (
                (
                    "call_fixed_purpose_variant",
                    call_fixed_purpose_variant.variant_id,
                ),
                (
                    "call_fixed_purpose_kind",
                    call_fixed_purpose_variant.rocq_kind,
                ),
                (
                    "installation_invariant",
                    call_fixed_purpose_variant.installation_invariant,
                ),
                ("cache_protocol", call_fixed_purpose_variant.cache_protocol),
                (
                    "stability_protocol",
                    call_fixed_purpose_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    call_fixed_purpose_variant.execution_protocol,
                ),
                ("part_protocol", call_fixed_purpose_variant.part_protocol),
            )
        )
    if call_alloc_init_variant is not None:
        values.extend(
            (
                ("call_alloc_init_variant", call_alloc_init_variant.variant_id),
                ("call_alloc_init_kind", call_alloc_init_variant.rocq_kind),
                (
                    "installation_invariant",
                    call_alloc_init_variant.installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    call_alloc_init_variant.producer_consumer_protocol,
                ),
                (
                    "stability_protocol",
                    call_alloc_init_variant.stability_protocol,
                ),
                (
                    "execution_protocol",
                    call_alloc_init_variant.execution_protocol,
                ),
                ("part_protocol", call_alloc_init_variant.part_protocol),
            )
        )
    if control_transfer_variant is not None:
        values.extend(
            (
                ("control_transfer_variant", control_transfer_variant.variant_id),
                ("control_transfer_kind", control_transfer_variant.rocq_kind),
                ("installation_invariant", control_transfer_variant.installation_invariant),
                ("producer_consumer_protocol", control_transfer_variant.producer_consumer_protocol),
                ("stability_protocol", control_transfer_variant.stability_protocol),
                ("execution_protocol", control_transfer_variant.execution_protocol),
                ("part_protocol", control_transfer_variant.part_protocol),
            )
        )
    if send_variant is not None:
        values.extend(
            (
                ("send_variant", send_variant.variant_id),
                ("send_kind", send_variant.rocq_kind),
                ("installation_invariant", send_variant.installation_invariant),
                ("producer_consumer_protocol", send_variant.producer_consumer_protocol),
                ("stability_protocol", send_variant.stability_protocol),
                ("execution_protocol", send_variant.execution_protocol),
                ("part_protocol", send_variant.part_protocol),
            )
        )
    if iterator_variant is not None:
        values.extend(
            (
                ("iterator_variant", iterator_variant.variant_id),
                ("iterator_kind", iterator_variant.rocq_kind),
                ("installation_invariant", iterator_variant.installation_invariant),
                ("producer_consumer_protocol", iterator_variant.producer_consumer_protocol),
                ("stability_protocol", iterator_variant.stability_protocol),
                ("execution_protocol", iterator_variant.execution_protocol),
                ("part_protocol", iterator_variant.part_protocol),
            )
        )
    return tuple(values)


def _matches(adapter: ExtractionAdapterSpec, rule: NormalizedRule) -> tuple[bool, str]:
    if adapter.rocq_renderer in {
        "pure-binary-int",
        "pure-binary-float",
        "pure-binary-exact-int-consuming",
        "pure-binary-float-consuming",
    }:
        return match_pure_binary(adapter, rule)
    if adapter.rocq_renderer.startswith("unpack-exact-"):
        return match_exact_sequence(adapter, rule)
    if adapter.rocq_renderer == "truthiness-exact-value":
        return match_exact_truthiness(adapter, rule)
    if adapter.rocq_renderer == "truthiness-type-version-always-true":
        return match_always_true(adapter, rule)
    if adapter.rocq_renderer == "load-super-attr-compiler-context":
        return match_load_super_attr(adapter, rule)
    if adapter.rocq_renderer == "load-const-producer-selected-stackref":
        return match_load_const(adapter, rule)
    if adapter.rocq_renderer == "comparison-exact-value":
        return match_exact_comparison(adapter, rule)
    if adapter.rocq_renderer == "comparison-exact-value-consuming":
        return match_consuming_exact_comparison(adapter, rule)
    if adapter.rocq_renderer == "subscript-direct":
        return match_direct_subscript(adapter, rule)
    if adapter.rocq_renderer == "subscript-hybrid-getitem":
        return match_hybrid_getitem(adapter, rule)
    if adapter.rocq_renderer == "load-global-ordered-cache":
        return match_load_global(adapter, rule)
    if adapter.rocq_renderer == "load-attr-versioned-cache":
        return match_load_attr(adapter, rule)
    if adapter.rocq_renderer == "load-attr-callable-frame":
        return match_load_attr_callable(adapter, rule)
    if adapter.rocq_renderer == "load-attr-method-descriptor-cache":
        return match_load_attr_method(adapter, rule)
    if adapter.rocq_renderer == "load-attr-class-descriptor-cache":
        return match_load_attr_class(adapter, rule)
    if adapter.rocq_renderer == "store-attr-versioned-mutation":
        return match_store_attr(adapter, rule)
    if adapter.rocq_renderer == "store-subscr-direct-mutation":
        return match_store_subscr(adapter, rule)
    if adapter.rocq_renderer == "contains-op-exact-container":
        return match_contains_op(adapter, rule)
    if adapter.rocq_renderer == "unicode-add-exact":
        return match_unicode_add(adapter, rule)
    if adapter.rocq_renderer == "binary-extend-descriptor-dispatch":
        return match_binary_extend(adapter, rule)
    if adapter.rocq_renderer == "call-python-function-frame":
        return match_call_frame(adapter, rule)
    if adapter.rocq_renderer in {
        "call-keyword-python-frame",
        "call-missing-recursion-witness",
        "call-keyword-non-python-vectorcall",
        "call-extended-python-frame",
        "call-extended-non-python-direct",
    }:
        return match_call_extended(adapter, rule)
    if adapter.rocq_renderer == "call-non-python-general-vectorcall":
        return match_call_non_python(adapter, rule)
    if adapter.rocq_renderer == "call-exact-cfunction-fastcall":
        return match_call_builtin(adapter, rule)
    if adapter.rocq_renderer == "call-exact-method-descriptor":
        return match_call_method_descriptor(adapter, rule)
    if adapter.rocq_renderer in {
        "call-exact-builtin-class-one-arg",
        "call-fixed-purpose-native-one-arg",
        "call-fixed-purpose-observable",
    }:
        return match_call_fixed_purpose(adapter, rule)
    if adapter.rocq_renderer == "call-alloc-init-frame-entry":
        return match_call_alloc_init(adapter, rule)
    if adapter.rocq_renderer in {
        "control-backward-transfer",
        "control-resume-check",
    }:
        return match_control_transfer(adapter, rule)
    if adapter.rocq_renderer == "send-ordered-dispatch":
        return match_send(adapter, rule)
    if adapter.rocq_renderer in {
        "iterator-get-iter-ordered-marker",
        "iterator-for-iter-tagged-dispatch",
    }:
        return match_iterator(adapter, rule)
    return False, f"matcher unavailable for backend {adapter.rocq_renderer}"


def validate_extraction_adapter(
    adapter: ExtractionAdapterSpec,
    rule: NormalizedRule,
) -> tuple[bool, str]:
    """Validate one already-selected human semantic profile.

    Automatic adapter synthesis selects the profile from construction/effect
    semantics.  This function retains the mature family-specific structural
    checks as a fail-closed validator; it does not search or rank adapters.
    """

    return _matches(adapter, rule)


def extraction_adapter_bindings(
    adapter: ExtractionAdapterSpec,
    rule: NormalizedRule,
) -> tuple[tuple[str, str], ...]:
    """Materialize source audit bindings for an already-selected profile."""

    matched, reason = validate_extraction_adapter(adapter, rule)
    if not matched:
        raise ValueError(f"selected semantic profile drifted: {reason}")
    return _bindings(adapter, rule)


def renderer_terminal_bindings(
    adapter: ExtractionAdapterSpec,
    rule: NormalizedRule,
) -> tuple[tuple[str, str], ...]:
    """Project renderer parameters after typed-grammar selection.

    This operation has no matching authority. It only assigns the stable
    parameter names consumed by artifact routing and mature Rocq renderers.
    """

    return _bindings(adapter, rule)


def match_normalized_rule(
    rule: NormalizedRule,
    adapters: tuple[ExtractionAdapterSpec, ...] | None = None,
) -> MatchResult:
    adapters = registered_extraction_adapters() if adapters is None else adapters
    candidates: list[ExtractionAdapterCandidate] = []
    rejections: list[ExtractionAdapterRejection] = []
    for adapter in adapters:
        matched, reason = _matches(adapter, rule)
        if matched:
            candidates.append(
                ExtractionAdapterCandidate(
                    template_id=adapter.adapter_id,
                    specificity=adapter.specificity,
                    bindings=_bindings(adapter, rule),
                )
            )
        else:
            rejections.append(ExtractionAdapterRejection(adapter.adapter_id, reason))

    if not candidates:
        return MatchResult(
            MatchStatus.UNSUPPORTED,
            rule.fingerprint(),
            None,
            (),
            (),
            tuple(rejections),
        )
    maximum = max(candidate.specificity for candidate in candidates)
    maximal = tuple(
        candidate for candidate in candidates if candidate.specificity == maximum
    )
    if len(maximal) != 1:
        return MatchResult(
            MatchStatus.AMBIGUOUS,
            rule.fingerprint(),
            None,
            (),
            tuple(candidates),
            tuple(rejections),
        )
    selected = maximal[0]
    return MatchResult(
        MatchStatus.UNIQUE,
        rule.fingerprint(),
        selected.adapter_id,
        selected.bindings,
        tuple(candidates),
        tuple(rejections),
    )


def match_rule(
    rule: SpecializationRule,
    generic_evidence: GenericOperationEvidence | None = None,
    adapters: tuple[ExtractionAdapterSpec, ...] | None = None,
    unpack_evidence: UnpackSequenceEvidence | None = None,
    truth_evidence: TruthinessEvidence | None = None,
    comparison_evidence: ComparisonEvidence | None = None,
    subscript_evidence: SubscriptEvidence | None = None,
    construction_evidence: ConstructionEvidence | None = None,
) -> MatchResult:
    return match_normalized_rule(
        normalize_rule(
            rule,
            generic_evidence,
            unpack_evidence,
            truth_evidence,
            comparison_evidence,
            subscript_evidence,
            construction_evidence,
        ),
        adapters,
    )
