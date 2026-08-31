from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutImplicitPythonFrameCallTests(unittest.TestCase):
    """Exercise 3.14's pre-record-uop Python frame CALL protocol."""

    def test_implicit_frame_calls_prove_and_mutations_fail_closed(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-fresh-3.14-8ece4da"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.call_capability_construction import (
                CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION,
                build_python_frame_call_construction_report,
            )
            from tools.cpython_specialize.call_exact_frame_ir import (
                derive_call_exact_frame_ir,
            )
            from tools.cpython_specialize.cache_construction import (
                CacheConstructionError,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                build_proof_plan,
                call_frame_construction_evidence,
                instantiate_rocq,
                match_rule,
                normalize_rule,
            )
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )
            from tools.cpython_specialize.source_effect_ir import (
                SourceEffectIndex,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_python_frame_call_construction_report(root)
            source_index = SourceEffectIndex.build_all(
                root, session.analyzer.lexer
            )
            assert (
                report.schema_version
                == CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION
            )
            executions = report.rules
            assert all(item.fast_inputs == () for item in executions)
            assert all(item.macro_parts[0] == "unused/1" for item in executions)
            assert all(
                item.guard_conditions[0] == "tstate -> interp -> eval_frame"
                for item in executions
            )
            assert all(
                item.installation_branch_facts[0].condition
                == "_PyInterpreterState_GET ( ) -> eval_frame"
                for item in executions
            )

            expected = {
                "CALL_PY_EXACT_ARGS": "direct-exact-implicit-stack",
                "CALL_BOUND_METHOD_EXACT_ARGS": (
                    "bound-exact-implicit-stack"
                ),
                "CALL_PY_GENERAL": "direct-general-implicit-stack",
                "CALL_BOUND_METHOD_GENERAL": (
                    "bound-general-implicit-stack"
                ),
            }
            results = {}
            for name, variant in expected.items():
                rule = extract_from_session(session, name)
                evidence = call_frame_construction_evidence(rule, report)
                assert evidence.variant_id == variant
                assert evidence.execution_protocol.endswith(
                    "+implicit-macro-stack-boundary"
                )
                if name.endswith("_EXACT_ARGS"):
                    frame_ir = derive_call_exact_frame_ir(
                        root,
                        rule,
                        report,
                        evidence,
                        source_index=source_index,
                    )
                    assert frame_ir.variant_id == variant
                    assert frame_ir.macro_stack_boundary == (
                        "implicit-generated-stack-boundary"
                    )
                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == (
                    "call.python-function-frame-entry.v1"
                )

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
                    generic_path_ir=provisional.generic_path_ir,
                )
                assert "rule_local_ctx_refines" in generated
                mark_positive_binding_validated(provisional, generated)

                renamed = replace(rule, name=f"ALPHA_{name}", opcode=65516)
                assert normalize_rule(
                    renamed, construction_evidence=evidence
                ).fingerprint() == normalize_rule(
                    rule, construction_evidence=evidence
                ).fingerprint()
                assert match_rule(
                    renamed, construction_evidence=evidence
                ).status is MatchStatus.UNIQUE
                instantiate_rocq(
                    renamed,
                    construction_evidence=evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                    generic_path_ir=provisional.generic_path_ir,
                )

                mutations = (
                    replace(
                        rule,
                        guards=(
                            replace(
                                rule.guards[0],
                                condition="tstate -> interp -> MUTATED",
                            ),
                            *rule.guards[1:],
                        ),
                    ),
                    replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action,
                            body=rule.fast_action.body.replace(
                                "LOAD_IP ( 0 )", "LOAD_PC ( 0 )"
                            ),
                        ),
                    ),
                    replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action, inputs=("unexpected",)
                        ),
                    ),
                    replace(
                        rule,
                        exits=(
                            replace(
                                rule.exits[0], classification="python_exception"
                            ),
                            *rule.exits[1:],
                        ),
                    ),
                )
                for index, changed in enumerate(mutations):
                    status = match_rule(
                        changed, construction_evidence=evidence
                    ).status
                    assert status is MatchStatus.UNSUPPORTED, (
                        name,
                        index,
                        status,
                    )

                wrong_evidence = replace(
                    evidence,
                    execution_protocol="mutated-frame-protocol",
                )
                assert match_rule(
                    rule, construction_evidence=wrong_evidence
                ).status is MatchStatus.UNSUPPORTED
                results[name] = {
                    "variant": variant,
                    "fingerprint": normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                }

            direct_rule = extract_from_session(session, "CALL_PY_EXACT_ARGS")
            changed_component = next(
                item
                for item in report.rules
                if item.target == "CALL_PY_EXACT_ARGS"
            )
            changed_report = replace(
                report,
                rules=tuple(
                    replace(
                        item,
                        fast_inputs=("func", "self", "args"),
                    )
                    if item is changed_component
                    else item
                    for item in report.rules
                ),
            )
            try:
                call_frame_construction_evidence(direct_rule, changed_report)
            except ValueError as error:
                assert "does not bind this rule" in str(error)
            else:
                raise AssertionError("mutated frame execution report accepted")

            try:
                call_frame_construction_evidence(
                    direct_rule,
                    replace(report, source_effect_bindings=()),
                )
            except ValueError as error:
                assert "SourceEffect binding" in str(error)
            else:
                raise AssertionError("missing frame source binding accepted")

            print(json.dumps(results, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out implicit Python-frame CALL subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result),
            {
                "CALL_PY_EXACT_ARGS",
                "CALL_BOUND_METHOD_EXACT_ARGS",
                "CALL_PY_GENERAL",
                "CALL_BOUND_METHOD_GENERAL",
            },
        )
        self.assertEqual(
            len({item["fingerprint"] for item in result.values()}), 4
        )


if __name__ == "__main__":
    unittest.main()
