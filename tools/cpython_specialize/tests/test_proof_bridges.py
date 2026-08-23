from __future__ import annotations

from dataclasses import replace
from itertools import combinations
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.cpython_specialize.effect_ir import (
    PROOF_EFFECT_IR_SCHEMA_VERSION,
    Effect,
    EffectKind,
    EffectPhase,
    ProofEffectIR,
    identified_effects,
)
from tools.cpython_specialize.rocq_codegen import (
    _bind_kernel_visible_capability_bridge,
    _capability_bridge_metadata,
)
from tools.cpython_specialize.templates.proof_bridges import (
    CAPABILITY_BRIDGE_THEOREM,
    CAPABILITY_CONJUNCTION_BRIDGE,
    CapabilityBridgeError,
    synthesize_capability_bridge_plan,
    validate_capability_bridge_plan,
)
from tools.cpython_specialize.templates.proof_synthesis import (
    synthesize_proof_goal,
)
from tools.cpython_specialize.templates.schema import TypedProofObligation


def _effect(
    kind: EffectKind,
    phase: EffectPhase,
    subject: str,
    *,
    relation: str | None = None,
) -> Effect:
    return Effect(
        kind=kind,
        phase=phase,
        subject=subject,
        relation=relation,
        origin="synthetic-bridge-test",
    )


def _goal(*optional: Effect) -> object:
    base = (
        _effect(
            EffectKind.SPECIALIZED_TRANSITION,
            EffectPhase.SPECIALIZED,
            "fast",
            relation="typed-action",
        ),
        _effect(
            EffectKind.GENERIC_TRANSITION,
            EffectPhase.GENERIC,
            "generic",
            relation="source-path",
        ),
        _effect(
            EffectKind.GUARD_PREDICATE,
            EffectPhase.GUARD,
            "guard",
            relation="typed-predicate",
        ),
        _effect(
            EffectKind.DEOPT,
            EffectPhase.SPECIALIZED,
            "deopt",
            relation="guard-failure",
        ),
        _effect(
            EffectKind.PURE_ACTION,
            EffectPhase.SPECIALIZED,
            "observation-boundary",
            relation="pure",
        ),
    )
    ir = ProofEffectIR(
        schema_version=PROOF_EFFECT_IR_SCHEMA_VERSION,
        effects=identified_effects((*base, *optional)),
    )
    return synthesize_proof_goal(ir)


CACHE_EFFECTS = (
    _effect(
        EffectKind.CACHE_READ,
        EffectPhase.SPECIALIZED,
        "cache",
        relation="typed-width",
    ),
    _effect(
        EffectKind.INSTALLER_PROTOCOL,
        EffectPhase.INSTALLER,
        "installer",
        relation="source-derived",
    ),
    _effect(
        EffectKind.VERSION_STABILITY,
        EffectPhase.MUTATION,
        "version",
        relation="guard-or-invalidation",
    ),
)
CALL_EFFECTS = (
    _effect(
        EffectKind.COUNTER_TRANSITION,
        EffectPhase.SPECIALIZED,
        "counter",
        relation="consume",
    ),
    _effect(
        EffectKind.FRAME_ENTRY,
        EffectPhase.SPECIALIZED,
        "frame",
        relation="counter-sensitive",
    ),
)
EXCEPTION_EFFECTS = (
    _effect(
        EffectKind.EXCEPTION_BOUNDARY,
        EffectPhase.SPECIALIZED,
        "exception",
        relation="python-exception",
    ),
)
ITERATOR_EFFECTS = (
    _effect(
        EffectKind.SELECTOR_PROTOCOL,
        EffectPhase.INSTALLER,
        "selector",
        relation="ordered-or-tagged",
    ),
)


class CapabilityBridgeTests(unittest.TestCase):
    def test_all_effect_subsets_use_one_conjunction_bridge_schema(self) -> None:
        bundles = (CACHE_EFFECTS, CALL_EFFECTS, EXCEPTION_EFFECTS, ITERATOR_EFFECTS)
        observed_fast_components: set[tuple[str, ...]] = set()
        for width in range(len(bundles) + 1):
            for selected in combinations(bundles, width):
                effects = tuple(effect for bundle in selected for effect in bundle)
                goal = _goal(*effects)
                plan = synthesize_capability_bridge_plan(goal)  # type: ignore[arg-type]
                self.assertEqual(validate_capability_bridge_plan(goal, plan), ())  # type: ignore[arg-type]
                self.assertEqual(
                    {bridge.bridge_schema_id for bridge in plan.bridges[:-1]},
                    {CAPABILITY_CONJUNCTION_BRIDGE},
                )
                fast = next(
                    bridge
                    for bridge in plan.bridges
                    if bridge.target_obligation == "fast-generic-agreement"
                )
                observed_fast_components.add(fast.component_kinds)
        self.assertEqual(len(observed_fast_components), 16)

    def test_call_cache_iterator_combination_is_one_parameterized_bridge(self) -> None:
        goal = _goal(
            *CACHE_EFFECTS,
            *CALL_EFFECTS,
            *EXCEPTION_EFFECTS,
            *ITERATOR_EFFECTS,
        )
        plan = synthesize_capability_bridge_plan(goal)  # type: ignore[arg-type]
        fast = next(
            bridge
            for bridge in plan.bridges
            if bridge.target_obligation == "fast-generic-agreement"
        )
        self.assertEqual(
            set(fast.component_kinds),
            {
                "installer-establishes-cache-invariant",
                "cache-stability-or-invalidation",
                "counter-transition-safety",
                "frame-entry-safety",
                "exception-observation-preservation",
                "selector-order-agreement",
            },
        )
        self.assertEqual(plan.composition_theorem, CAPABILITY_BRIDGE_THEOREM)

    def test_source_names_do_not_change_bridge_identity(self) -> None:
        original = _goal(*CALL_EFFECTS, *ITERATOR_EFFECTS)
        renamed_effects = tuple(
            replace(effect, subject=f"alpha-{index}", semantic_sha256="")
            for index, effect in enumerate((*CALL_EFFECTS, *ITERATOR_EFFECTS))
        )
        renamed = _goal(*renamed_effects)
        self.assertEqual(
            synthesize_capability_bridge_plan(original).semantic_sha256,  # type: ignore[arg-type]
            synthesize_capability_bridge_plan(renamed).semantic_sha256,  # type: ignore[arg-type]
        )

    def test_unknown_lower_obligation_fails_closed(self) -> None:
        goal = _goal()
        invented = TypedProofObligation(
            obligation_id="obligation.invented-effect-safety.0",
            kind="invented-effect-safety",
            required_capabilities=("specialized-transition",),
            semantic_contract_schema_ids=(),
            parameters=(),
            conclusion="invented",
            semantic_sha256="0" * 64,
        )
        drifted = replace(goal, obligations=(*goal.obligations, invented))  # type: ignore[attr-defined]
        with self.assertRaises(CapabilityBridgeError):
            synthesize_capability_bridge_plan(drifted)

    def test_codegen_binds_the_canonical_bridge_plan(self) -> None:
        goal = _goal(*CACHE_EFFECTS, *ITERATOR_EFFECTS)
        metadata = _capability_bridge_metadata(goal)  # type: ignore[arg-type]
        self.assertIn("capability-bridge-plan-sha256", metadata)
        self.assertIn("cache-stability-or-invalidation", metadata)
        self.assertIn("selector-order-agreement", metadata)
        self.assertIn(
            "@CPythonEffectBridges.typed_conditional_contextual_refinement",
            metadata,
        )

    def test_codegen_materializes_selected_leaves_as_kernel_types(self) -> None:
        goal = _goal(*CACHE_EFFECTS, *CALL_EFFECTS, *ITERATOR_EFFECTS)
        source = """From CRIS.cpython_common Require Import Specialization.
Module Synthetic.
  Definition extracted_proof_obligations : True.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact I.
    - exact I.
    - exact I.
  Defined.
End Synthetic.
"""
        bound = _bind_kernel_visible_capability_bridge(
            source, goal  # type: ignore[arg-type]
        )
        self.assertIn(
            "CPythonEffectBridges.CacheStabilityOrInvalidation", bound
        )
        self.assertIn("CPythonEffectBridges.CounterTransitionSafety", bound)
        self.assertIn("CPythonEffectBridges.FrameEntrySafety", bound)
        self.assertIn("CPythonEffectBridges.SelectorOrderAgreement", bound)
        self.assertIn(
            "CPythonEffectBridges.assemble_selected_stage_obligations",
            bound,
        )
        self.assertNotIn(
            "CPythonEffectBridges.assemble_stage_obligations", bound
        )

    def test_missing_selected_leaf_evidence_is_a_kernel_type_error(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        common = """From Stdlib Require Import List Bool.
From CRIS.cpython_common Require Import Specialization.
Module TypedLeafMutation.
  Import CPythonSpecialization CPythonEffectBridges.
  Definition semantics : Semantics :=
    {| State := unit;
       Outcome := unit;
       guard := fun _ => true;
       fast_path_precondition := fun _ => True;
       specialized := fun _ => tt;
       generic := fun _ => tt;
       deopt := fun state => state;
       contextual_refinement := fun _ _ => True |}.
  Definition Hfast : StageStatement semantics FastStage.
  Proof. intros state Hguard. exact I. Defined.
  Definition required : list (LowerObligationKind FastStage) :=
    CacheStabilityOrInvalidation :: FrameEntrySafety :: nil.
  Definition certificate : StageCertificate semantics FastStage required :=
    @Build_StageCertificate semantics FastStage required
      Hfast __EVIDENCE__.
End TypedLeafMutation.
"""
        command = [
            str(rocq),
            "compile",
            "-Q",
            "sequential/cpython_common",
            "CRIS.cpython_common",
        ]
        with tempfile.TemporaryDirectory() as directory:
            good = Path(directory) / "Good.v"
            good.write_text(
                common.replace("__EVIDENCE__", "(Hfast, (Hfast, tt))")
            )
            good_result = subprocess.run(
                [*command, str(good)],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                good_result.returncode,
                0,
                msg=f"{good_result.stdout}\n{good_result.stderr}",
            )
            bad = Path(directory) / "Bad.v"
            bad.write_text(common.replace("__EVIDENCE__", "(Hfast, tt)"))
            bad_result = subprocess.run(
                [*command, str(bad)],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(bad_result.returncode, 0)
            self.assertIn("Error", bad_result.stderr)


if __name__ == "__main__":
    unittest.main()
