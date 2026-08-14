"""Compositional exact-value truthiness extraction adapter.

The reviewed catalogs below describe *atomic* value domains and semantic
actions.  Complete guard/action/cleanup combinations are intentionally absent:
the stack protocol is derived by :func:`compose_linear_stack`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json

from ...predicate_semantics import PREDICATE_SEMANTIC_CATALOG
from ..action_precondition_semantics import classify_action_precondition
from ..normalize import NormalizedRule
from ..schema import TEMPLATE_SCHEMA_VERSION, TemplateSpec
from ..stack_composition import LinearStackComposition, compose_linear_stack


TRUTHINESS_COMPONENT_SCHEMA_VERSION = 1
TRUTHINESS_INLINE_CACHE_WIDTH = 3


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode()
    ).hexdigest()


@dataclass(frozen=True)
class TruthinessActionContract:
    semantic_id: str
    discriminator_feature: str
    required_features: tuple[str, ...]
    required_domain: str
    semantic_boundary: str
    source_helper: str | None
    result_mode: str
    consuming_resource_features: tuple[str, ...] = ()
    retaining_resource_features: tuple[str, ...] = ()
    allowed_internal_preconditions: tuple[str, ...] = ()
    semantic_sha256: str = ""

    def with_identity(self) -> "TruthinessActionContract":
        if self.semantic_sha256:
            return self
        payload = {key: value for key, value in asdict(self).items() if key != "semantic_sha256"}
        return TruthinessActionContract(
            **payload, semantic_sha256=_digest(payload)
        )


TRUTHINESS_ACTION_CONTRACTS = tuple(
    contract.with_identity()
    for contract in (
        TruthinessActionContract(
            semantic_id="truth-action.identity-bool.v1",
            discriminator_feature="truth-bool-check",
            required_features=("truth-bool-check",),
            required_domain="exact-bool",
            semantic_boundary="direct-uop",
            source_helper=None,
            result_mode="identity-input",
        ),
        TruthinessActionContract(
            semantic_id="truth-action.long-zero-test.v1",
            discriminator_feature="truth-long-is-zero",
            required_features=(
                "truth-long-is-zero",
                "bool-false-constant",
                "bool-true-constant",
            ),
            required_domain="exact-int",
            semantic_boundary="direct-uop",
            source_helper=None,
            result_mode="computed-bool",
            consuming_resource_features=("close-input", "dead-input"),
            retaining_resource_features=("dead-input",),
            allowed_internal_preconditions=(
                "contract:truth-branch-singleton-ownership",
            ),
        ),
        TruthinessActionContract(
            semantic_id="truth-action.list-size-test.v1",
            discriminator_feature="list-size",
            required_features=(
                "list-size",
                "bool-false-constant",
                "bool-true-constant",
            ),
            required_domain="exact-list",
            semantic_boundary="helper-call",
            source_helper="PyList_GET_SIZE",
            result_mode="computed-bool",
            consuming_resource_features=("decref-inputs",),
            retaining_resource_features=("dead-input",),
        ),
        TruthinessActionContract(
            semantic_id="truth-action.none-is-false.v1",
            discriminator_feature="truth-none-check",
            required_features=("truth-none-check", "bool-false-constant"),
            required_domain="none-singleton",
            semantic_boundary="direct-uop",
            source_helper=None,
            result_mode="computed-bool",
            consuming_resource_features=("dead-input",),
        ),
        TruthinessActionContract(
            semantic_id="truth-action.unicode-empty-test.v1",
            discriminator_feature="truth-unicode-empty",
            required_features=(
                "truth-unicode-empty",
                "bool-false-constant",
                "bool-true-constant",
            ),
            required_domain="exact-string",
            semantic_boundary="direct-uop",
            source_helper=None,
            result_mode="computed-bool",
            consuming_resource_features=("close-input", "dead-input"),
            retaining_resource_features=("dead-input",),
            allowed_internal_preconditions=(
                "contract:truth-branch-singleton-ownership",
                "contract:truth-branch-nonempty",
            ),
        ),
    )
)


# This is a logical-domain binding, not a complete source protocol variant.
TRUTHINESS_ROCQ_KIND_BY_DOMAIN = {
    "exact-bool": "KBool",
    "exact-compact-int": "KInt",
    "exact-int": "KIntExact",
    "exact-list": "KList",
    "none-singleton": "KNone",
    "exact-string": "KString",
}


_DOMAIN_PARENTS = {
    "exact-compact-int": ("exact-int",),
}


def domain_implies(actual: str, required: str) -> bool:
    if actual == required:
        return True
    pending = list(_DOMAIN_PARENTS.get(actual, ()))
    seen: set[str] = set()
    while pending:
        current = pending.pop()
        if current == required:
            return True
        if current in seen:
            continue
        seen.add(current)
        pending.extend(_DOMAIN_PARENTS.get(current, ()))
    return False


@dataclass(frozen=True)
class TruthinessComposition:
    schema_version: int
    guard_domain: str
    installed_domain: str | None
    action: TruthinessActionContract
    stack: LinearStackComposition
    rocq_kind: str
    semantic_sha256: str


@dataclass(frozen=True)
class TruthinessCompositionResult:
    composition: TruthinessComposition | None
    diagnostics: tuple[str, ...]

    @property
    def ready(self) -> bool:
        return self.composition is not None and not self.diagnostics


def _resolve_action(rule: NormalizedRule) -> tuple[TruthinessActionContract | None, tuple[str, ...]]:
    ownership_features = {"close-input", "decref-inputs"}
    core = tuple(
        feature
        for feature in rule.action.semantic_features
        if feature not in ownership_features
    )
    candidates = tuple(
        contract
        for contract in TRUTHINESS_ACTION_CONTRACTS
        if contract.discriminator_feature in core
        and contract.required_features == core
    )
    if len(candidates) != 1:
        return None, ("truthiness action has no unique atomic semantic contract",)
    contract = candidates[0]
    if rule.action.semantic_boundary != contract.semantic_boundary:
        return None, ("truthiness action semantic boundary changed",)
    if rule.action.helper != contract.source_helper:
        return None, ("truthiness action helper binding changed",)
    if rule.action.kind != "uop" or rule.action.semantic_operation is not None:
        return None, ("truthiness action is not a direct semantic uop",)
    if contract.result_mode == "identity-input":
        if rule.action.output_origins != ("input:0",):
            return None, ("identity truth action no longer returns its input",)
    else:
        if not rule.action.output_origins or rule.action.output_origins[0] != "fresh-result":
            return None, ("computed truth action does not produce a fresh result",)
    expected_resources = (
        contract.consuming_resource_features
        if rule.action.output_arity == 1
        else contract.retaining_resource_features
    )
    if rule.action.resource_features != expected_resources:
        return None, ("truthiness action resource transition changed",)
    return contract, ()


def analyze_truthiness_composition(
    rule: NormalizedRule,
    *,
    require_installation: bool = True,
) -> TruthinessCompositionResult:
    diagnostics: list[str] = []
    if len(rule.guards) != 1:
        return TruthinessCompositionResult(
            None, (f"guard count is {len(rule.guards)}, expected 1",)
        )
    guard = rule.guards[0]
    if guard.predicate_semantic_id is None or guard.predicate_semantic_sha256 is None:
        diagnostics.append("runtime guard lacks a reviewed predicate semantic binding")
    else:
        try:
            entry = PREDICATE_SEMANTIC_CATALOG.entry(guard.predicate_semantic_id)
        except ValueError:
            diagnostics.append("runtime guard predicate semantic binding is unknown")
        else:
            if (
                entry.semantic_sha256 != guard.predicate_semantic_sha256
                or entry.semantic_kind != guard.semantic_kind
            ):
                diagnostics.append("runtime guard predicate semantic binding drifted")
    if guard.exit_kind != "EXIT_IF":
        diagnostics.append("truthiness guard is not an EXIT_IF transition")
    if guard.stack_offsets != (0,) or guard.physical_offsets != ("0",):
        diagnostics.append("truthiness guard no longer observes TOS")
    if guard.semantic_kind not in TRUTHINESS_ROCQ_KIND_BY_DOMAIN:
        diagnostics.append("runtime guard domain has no Rocq logical binding")

    installed_domain = rule.truth_value_domain
    if require_installation and (
        installed_domain is None or rule.truth_selector_predicate is None
    ):
        diagnostics.append("TO_BOOL installation evidence is missing")
    if installed_domain is not None and rule.truth_selector_predicate is not None:
        try:
            selector = PREDICATE_SEMANTIC_CATALOG.entry(
                rule.truth_selector_semantic_id or ""
            )
        except ValueError:
            selector = None
        if selector is None:
            diagnostics.append("installer selector lacks a reviewed predicate semantic binding")
        elif (
            selector.c_predicate != rule.truth_selector_predicate
            or selector.semantic_sha256
            != rule.truth_selector_semantic_sha256
            or selector.semantic_kind != installed_domain
            or "installation" not in selector.source_contexts
        ):
            diagnostics.append("installer selector semantic binding changed")
        if not domain_implies(guard.semantic_kind, installed_domain):
            diagnostics.append("runtime guard does not imply the installed value domain")

    action, action_diagnostics = _resolve_action(rule)
    diagnostics.extend(action_diagnostics)
    stack_result = compose_linear_stack(rule.parts, rule.action)
    diagnostics.extend(stack_result.diagnostics)
    if stack_result.composition is not None and (
        stack_result.composition.cache_skip_width != TRUTHINESS_INLINE_CACHE_WIDTH
    ):
        diagnostics.append("truthiness inline-cache width changed")
    if action is not None and not domain_implies(
        guard.semantic_kind, action.required_domain
    ):
        diagnostics.append("runtime guard does not establish the action domain")
    for precondition in rule.action.preconditions:
        if (
            precondition.predicate_semantic_id is None
            or precondition.predicate_semantic_sha256 is None
        ):
            internal = classify_action_precondition(precondition)
            if (
                action is None
                or internal is None
                or internal.effect_relation
                not in action.allowed_internal_preconditions
            ):
                diagnostics.append(
                    "action precondition lacks reviewed semantic discharge"
                )
            continue
        try:
            precondition_entry = PREDICATE_SEMANTIC_CATALOG.entry(
                precondition.predicate_semantic_id
            )
        except ValueError:
            diagnostics.append("action precondition predicate semantics are unknown")
            continue
        if (
            precondition_entry.c_predicate != precondition.predicate
            or precondition_entry.semantic_sha256
            != precondition.predicate_semantic_sha256
            or precondition_entry.semantic_kind != precondition.semantic_kind
            or "fast-action-assert" not in precondition_entry.source_contexts
        ):
            diagnostics.append("action precondition predicate semantic binding drifted")
        elif not domain_implies(guard.semantic_kind, precondition.semantic_kind):
            diagnostics.append("runtime guard does not establish an action precondition")
    if rule.runtime_effects:
        diagnostics.append("truthiness action gained an unmodeled runtime effect")
    if tuple(
        (item.exit_kind, item.classification) for item in rule.exits
    ) != (("EXIT_IF", "specialization_guard"),):
        diagnostics.append("truthiness exit profile changed")

    if diagnostics or action is None or stack_result.composition is None:
        return TruthinessCompositionResult(None, tuple(diagnostics))
    rocq_kind = TRUTHINESS_ROCQ_KIND_BY_DOMAIN[guard.semantic_kind]
    payload = {
        "schema_version": TRUTHINESS_COMPONENT_SCHEMA_VERSION,
        "guard_domain": guard.semantic_kind,
        "installed_domain": installed_domain,
        "action_semantic_sha256": action.semantic_sha256,
        "stack_semantic_sha256": stack_result.composition.semantic_sha256,
        "rocq_kind": rocq_kind,
    }
    return TruthinessCompositionResult(
        TruthinessComposition(
            schema_version=TRUTHINESS_COMPONENT_SCHEMA_VERSION,
            guard_domain=guard.semantic_kind,
            installed_domain=installed_domain,
            action=action,
            stack=stack_result.composition,
            rocq_kind=rocq_kind,
            semantic_sha256=_digest(payload),
        ),
        (),
    )


def resolve_truthiness_composition(
    rule: NormalizedRule,
    *,
    require_installation: bool = True,
) -> TruthinessComposition | None:
    return analyze_truthiness_composition(
        rule, require_installation=require_installation
    ).composition


EXACT_VALUE_TRUTHINESS = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="truthiness.exact-value.v1",
    family="TO_BOOL",
    value_domain="exact-value",
    semantic_boundary="component-derived",
    action_kind="uop",
    guard_predicate="$predicate-semantic-catalog",
    operations=("truth-test",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=("EXIT_IF", "specialization_guard"),
    proof_backend="truthiness-exact-value",
    specificity=100,
    requires_installation_evidence=True,
)


EXACT_TRUTHINESS_TEMPLATES = (EXACT_VALUE_TRUTHINESS,)


def match_exact_truthiness(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != template.family or rule.deopt_target != template.family:
        return False, "family/deopt target differs from TO_BOOL"
    result = analyze_truthiness_composition(rule)
    if not result.ready:
        return False, "; ".join(result.diagnostics)
    return True, "matched by atomic truth/action/stack composition"
