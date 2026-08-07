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
            import tempfile
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.call_capability_construction import (
                build_python_frame_call_construction_report,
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

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_python_frame_call_construction_report(root)
            executions = (
                report.execution,
                report.bound_method_execution,
                report.general_execution,
                report.bound_method_general_execution,
            )
            assert all(item.fast_inputs == () for item in executions)
            assert all(item.macro_parts[0] == "unused/1" for item in executions)
            assert all(
                item.guard_conditions[0] == "tstate -> interp -> eval_frame"
                for item in executions
            )
            assert report.installation.failure_checks[0].condition == (
                "_PyInterpreterState_GET ( ) -> eval_frame"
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
            changed_report = replace(
                report,
                execution=replace(
                    report.execution,
                    fast_inputs=("func", "self", "args"),
                ),
            )
            try:
                call_frame_construction_evidence(direct_rule, changed_report)
            except ValueError as error:
                assert "does not bind this rule" in str(error)
            else:
                raise AssertionError("mutated frame execution report accepted")

            specialize = root / "Python" / "specialize.c"
            source = specialize.read_text()
            original = "if (_PyInterpreterState_GET()->eval_frame) {"
            assert original in source
            with tempfile.TemporaryDirectory() as temporary:
                changed_source = Path(temporary) / "specialize.c"
                changed_source.write_text(
                    source.replace(
                        original,
                        "if (_PyInterpreterState_GET()->eval_frame != NULL) {",
                    )
                )
                try:
                    build_python_frame_call_construction_report(
                        root, specialize_source=changed_source
                    )
                except CacheConstructionError as error:
                    assert "installation failures changed" in str(error)
                else:
                    raise AssertionError("mutated PEP 523 installer accepted")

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
