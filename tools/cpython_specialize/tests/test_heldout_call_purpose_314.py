from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutCallPurpose314Tests(unittest.TestCase):
    """Exercise 3.14's consuming, inline-guard fixed-purpose CALLs."""

    def test_consuming_variants_match_and_protocol_mutations_fail_closed(
        self,
    ) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-fresh-3.14-8ece4da"
        cpython_root = Path(os.environ.get("CPYTHON_314_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython 3.14 checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.call_purpose_construction import (
                build_call_purpose_construction_report,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                call_purpose_construction_evidence,
                instantiate_rocq,
                match_rule,
            )
            from tools.cpython_specialize.templates.capabilities import (
                CALL_PURPOSE_CAPABILITY,
                call_capability,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_call_purpose_construction_report(root)
            assert report.schema_version == 3
            assert report.generic_call.protocol == (
                "consuming-vectorcall-with-instrumentation-events"
            )
            assert report.generic_call.periodic_helper == "inline-handle-pending"
            assert report.generic_call.periodic_definition_source_file == (
                "Python/bytecodes.c"
            )
            assert report.generic_call.periodic_definition_line > 0
            assert report.generic_call.handles_pending_events
            assert report.generic_call.periodic_suppression_condition is None
            names = (
                "CALL_BUILTIN_CLASS",
                "CALL_ISINSTANCE",
                "CALL_LIST_APPEND",
            )
            variants = {}
            for name in names:
                rule = extract_from_session(session, name)
                assert call_capability(rule) == CALL_PURPOSE_CAPABILITY
                evidence = call_purpose_construction_evidence(rule, report)
                assert evidence.variant_id.endswith("-consuming")
                assert "+consuming+" in evidence.execution_protocol
                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                generated = instantiate_rocq(
                    rule, construction_evidence=evidence
                )
                assert "CallPurposeConstructionExtracted" in generated
                assert "Theorem extracted_refinement" in generated

                first_guard = rule.guards[0]
                changed_guard = (
                    replace(
                        first_guard,
                        condition=(first_guard.condition or "condition")
                        + " MUTATED",
                    )
                    if first_guard.predicate is None
                    else replace(
                        first_guard,
                        predicate=first_guard.predicate + "_MUTATED",
                    )
                )
                assert match_rule(
                    replace(rule, guards=(changed_guard,) + rule.guards[1:]),
                    construction_evidence=evidence,
                ).status is MatchStatus.UNSUPPORTED
                assert match_rule(
                    rule,
                    construction_evidence=replace(
                        evidence, execution_protocol="mutated-protocol"
                    ),
                ).status is MatchStatus.UNSUPPORTED
                variants[name] = evidence.variant_id

            try:
                first = extract_from_session(session, names[0])
                call_purpose_construction_evidence(
                    first,
                    replace(
                        report,
                        generic_call=replace(
                            report.generic_call,
                            checks_periodic_at_end=False,
                        ),
                    ),
                )
            except ValueError as error:
                assert "generic CALL observation" in str(error)
            else:
                raise AssertionError("mutated generic CALL protocol accepted")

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
                "held-out CALL purpose subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result),
            {"CALL_BUILTIN_CLASS", "CALL_ISINSTANCE", "CALL_LIST_APPEND"},
        )
        self.assertTrue(
            all(value.endswith("-consuming") for value in result.values())
        )


if __name__ == "__main__":
    unittest.main()
