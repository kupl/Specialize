from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutLoadAttrMethodTier1Tests(unittest.TestCase):
    """Exercise 3.14's no-record/secondary-DEOPT LOAD_ATTR protocols."""

    def test_direct_and_class_tier1_variants_match_and_validate(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-source"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.load_class_construction import (
                build_load_class_construction_report,
            )
            from tools.cpython_specialize.version_invalidation import (
                build_version_invalidation_report,
            )
            from tools.cpython_specialize.versioned_property import (
                build_versioned_property_report,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                instantiate_rocq,
                load_attr_class_construction_evidence,
                load_attr_construction_evidence,
                match_rule,
            )
            from tools.cpython_specialize.templates.artifacts import (
                artifact_for_plan,
            )
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            invalidation = build_version_invalidation_report(root)
            cases = []
            for name, group, template_id in (
                (
                    "LOAD_ATTR_INSTANCE_VALUE",
                    "inline-values",
                    "load-attr.versioned-direct-cache-tier1-owner-close.v1",
                ),
                (
                    "LOAD_ATTR_WITH_HINT",
                    "materialized-dict-hint",
                    "load-attr.versioned-direct-cache-tier1-owner-close.v1",
                ),
            ):
                rule = extract_from_session(session, name)
                report = build_versioned_property_report(
                    root, construction_groups=(group,)
                )
                evidence = load_attr_construction_evidence(
                    rule, report, invalidation
                )
                cases.append((rule, evidence, template_id))

            class_rule = extract_from_session(session, "LOAD_ATTR_CLASS")
            class_report = build_load_class_construction_report(
                root, metaclass_checks=(False,)
            )
            class_evidence = load_attr_class_construction_evidence(
                class_rule, class_report, invalidation
            )
            cases.append(
                (
                    class_rule,
                    class_evidence,
                    "load-attr.class-descriptor-cache-tier1-no-record.v1",
                )
            )

            result = {}
            for index, (rule, evidence, template_id) in enumerate(cases):
                matched = match_rule(rule, construction_evidence=evidence)
                assert matched.status is MatchStatus.UNIQUE, matched
                assert matched.selected_template == template_id, matched
                provisional = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                assert provisional.template_id == template_id
                assert provisional.proof_status is ProofStatus.OPEN
                assert provisional.trust_status is TrustStatus.CONTRACTS_USED
                assert artifact_for_plan(provisional) is not None
                generated = instantiate_rocq(
                    rule,
                    construction_evidence=evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                )
                validated = mark_positive_binding_validated(
                    provisional, generated
                )
                assert validated.positive_binding_validation_status == "passed"

                renamed = replace(
                    rule, name=f"ALPHA_TIER1_{index}", opcode=65480 + index
                )
                renamed_match = match_rule(
                    renamed, construction_evidence=evidence
                )
                assert renamed_match.status is MatchStatus.UNIQUE, renamed_match
                assert renamed_match.selected_template == template_id

                changed_action = replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        outputs=rule.fast_action.outputs + ("owner_copy",),
                    ),
                )
                assert match_rule(
                    changed_action, construction_evidence=evidence
                ).status is MatchStatus.UNSUPPORTED

                missing_contract = replace(
                    rule,
                    fast_action=replace(rule.fast_action, trusted_contract=""),
                )
                open_plan = build_proof_plan(
                    missing_contract, construction_evidence=evidence
                )
                assert open_plan.proof_status is ProofStatus.OPEN
                assert open_plan.trust_status is TrustStatus.CONTRACT_REQUIRED
                result[rule.name] = template_id

            print(json.dumps(result, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
            timeout=240,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out LOAD_ATTR direct/class subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result),
            {
                "LOAD_ATTR_INSTANCE_VALUE",
                "LOAD_ATTR_WITH_HINT",
                "LOAD_ATTR_CLASS",
            },
        )

    def test_method_variants_prove_and_protocol_mutations_fail_closed(
        self,
    ) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-source"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.ir import UopPart
            from tools.cpython_specialize.load_method_construction import (
                build_load_method_construction_report,
            )
            from tools.cpython_specialize.version_invalidation import (
                build_version_invalidation_report,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                instantiate_rocq,
                load_attr_method_construction_evidence,
                match_rule,
            )
            from tools.cpython_specialize.templates.capabilities import (
                LOAD_ATTR_METHOD_CAPABILITY,
                load_attr_capability,
            )
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_load_method_construction_report(root)
            invalidation = build_version_invalidation_report(root)
            names = (
                "LOAD_ATTR_METHOD_LAZY_DICT",
                "LOAD_ATTR_METHOD_NO_DICT",
                "LOAD_ATTR_METHOD_WITH_VALUES",
                "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
                "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
            )
            variants = {}
            for name in names:
                rule = extract_from_session(session, name)
                assert load_attr_capability(rule) == LOAD_ATTR_METHOD_CAPABILITY
                evidence = load_attr_method_construction_evidence(
                    rule, report, invalidation
                )
                assert evidence.variant_id.endswith("-tier1-deopt")
                assert evidence.execution_protocol.endswith(
                    "+tier1-no-record-secondary-deopt"
                )
                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                provisional = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                generated = instantiate_rocq(
                    rule,
                    construction_evidence=evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                )
                mark_positive_binding_validated(provisional, generated)

                renamed = replace(rule, name=f"ALPHA_{name}", opcode=65510)
                assert load_attr_capability(renamed) == LOAD_ATTR_METHOD_CAPABILITY
                assert match_rule(
                    renamed, construction_evidence=evidence
                ).status is MatchStatus.UNIQUE

                wrong_evidence = replace(
                    evidence,
                    execution_protocol=evidence.execution_protocol.replace(
                        "+tier1-no-record-secondary-deopt", ""
                    ),
                )
                assert match_rule(
                    rule, construction_evidence=wrong_evidence
                ).status is MatchStatus.UNSUPPORTED

                missing_contract = replace(
                    rule,
                    fast_action=replace(rule.fast_action, trusted_contract=""),
                )
                open_plan = build_proof_plan(
                    missing_contract, construction_evidence=evidence
                )
                assert open_plan.proof_status is ProofStatus.OPEN
                assert open_plan.trust_status is TrustStatus.CONTRACT_REQUIRED
                variants[name] = evidence.variant_id

            guarded = extract_from_session(
                session, "LOAD_ATTR_METHOD_WITH_VALUES"
            )
            retained_exits = replace(
                guarded,
                guards=tuple(
                    replace(guard, exit_kind="EXIT_IF")
                    for guard in guarded.guards
                ),
            )
            try:
                load_attr_method_construction_evidence(
                    retained_exits, report, invalidation
                )
            except ValueError as error:
                assert "tier/guard-exit" in str(error)
            else:
                raise AssertionError("mismatched retained exits accepted")

            parts = list(guarded.parts)
            index = next(
                index
                for index, part in enumerate(parts)
                if isinstance(part, UopPart)
            )
            parts[index] = replace(parts[index], annotations=("tier2",))
            fake_record = replace(guarded, parts=tuple(parts))
            try:
                load_attr_method_construction_evidence(
                    fake_record, report, invalidation
                )
            except ValueError as error:
                assert "tier/guard-exit" in str(error)
            else:
                raise AssertionError("fake tier2 record accepted")

            print(json.dumps(variants, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
            timeout=240,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out LOAD_ATTR method subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(len(result), 5)
        self.assertTrue(
            all(value.endswith("-tier1-deopt") for value in result.values())
        )


if __name__ == "__main__":
    unittest.main()
