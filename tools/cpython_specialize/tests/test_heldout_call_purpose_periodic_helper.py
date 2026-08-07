from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutCallPurposePeriodicHelperTests(unittest.TestCase):
    """Exercise the LOAD_SPECIAL-aware generic CALL periodic boundary."""

    def test_helper_protocol_matches_and_mutations_fail_closed(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-fresh-f20b504b"
        cpython_root = Path(
            os.environ.get("CPYTHON_SECOND_HELDOUT_ROOT", default)
        )
        if not cpython_root.is_dir():
            self.skipTest(
                f"second held-out CPython checkout not found: {cpython_root}"
            )

        program = textwrap.dedent(
            r"""
            import json
            import sys
            from dataclasses import replace
            from pathlib import Path
            from unittest.mock import patch

            from tools.cpython_specialize.cache_construction import (
                CacheConstructionError,
            )
            from tools.cpython_specialize.call_purpose_construction import (
                _periodic_helper_evidence,
                build_call_purpose_construction_report,
            )
            from tools.cpython_specialize.call_purpose_construction_rocq_codegen import (
                CallPurposeConstructionCodegenError,
                generate_call_purpose_construction_rocq,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                build_proof_plan,
                call_purpose_construction_evidence,
                instantiate_rocq,
                match_rule,
            )
            from tools.cpython_specialize.templates.artifacts import (
                artifact_for_plan,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_call_purpose_construction_report(root)
            generic = report.generic_call
            assert report.schema_version == 3
            assert generic.protocol == (
                "retained-instrumented-vectorcall-load-special-suppression"
            )
            assert generic.periodic_helper == "check_periodics_at_end"
            assert generic.periodic_definition_source_file == (
                "Python/ceval_macros.h"
            )
            assert generic.periodic_definition_line > 0
            assert generic.handles_pending_events
            assert generic.periodic_suppression_condition == (
                "frame -> instr_ptr [ - 1 ] . op . code == LOAD_SPECIAL"
            )
            expected_scope = (
                "outside_initial_signal_quiescent_profile_when_"
                "previous_opcode_is_not_load_special"
            )
            assert all(
                region.scope == expected_scope
                for region in report.verification_failure_regions
            )

            construction_rocq = generate_call_purpose_construction_rocq(report)
            assert '"check_periodics_at_end"' in construction_rocq
            assert '"frame -> instr_ptr [ - 1 ] . op . code == LOAD_SPECIAL"' in (
                construction_rocq
            )
            assert "Axiom " not in construction_rocq
            assert "Parameter " not in construction_rocq

            variants = {}
            for index, name in enumerate(
                ("CALL_BUILTIN_CLASS", "CALL_ISINSTANCE", "CALL_LIST_APPEND")
            ):
                rule = extract_from_session(session, name)
                evidence = call_purpose_construction_evidence(rule, report)
                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                generated = instantiate_rocq(
                    rule, construction_evidence=evidence
                )
                assert "CallPurposeConstructionExtracted" in generated
                assert "Theorem extracted_refinement" in generated

                renamed = replace(
                    rule,
                    name=f"ALPHA_PURPOSE_{index}",
                    opcode=64000 + index,
                )
                assert match_rule(
                    renamed, construction_evidence=evidence
                ).status is MatchStatus.UNIQUE
                assert artifact_for_plan(
                    build_proof_plan(rule, construction_evidence=evidence)
                ) == artifact_for_plan(
                    build_proof_plan(renamed, construction_evidence=evidence)
                )
                variants[name] = evidence.variant_id

            mutations = (
                replace(generic, periodic_suppression_condition=None),
                replace(generic, periodic_helper="check_periodics"),
                replace(generic, handles_pending_events=False),
                replace(generic, periodic_definition_line=0),
            )
            builtin = extract_from_session(session, "CALL_BUILTIN_CLASS")
            for changed in mutations:
                changed_report = replace(report, generic_call=changed)
                try:
                    call_purpose_construction_evidence(
                        builtin, changed_report
                    )
                except ValueError as error:
                    assert "generic CALL observation protocol changed" in str(error)
                else:
                    raise AssertionError("mutated periodic evidence was accepted")
                try:
                    generate_call_purpose_construction_rocq(changed_report)
                except CallPurposeConstructionCodegenError as error:
                    assert "generic CALL evidence changed" in str(error)
                else:
                    raise AssertionError("mutated codegen evidence was accepted")

            ceval_path = root / "Python" / "ceval_macros.h"
            source = ceval_path.read_text()
            source_mutations = (
                source.replace("== LOAD_SPECIAL", "== LOAD_ATTR", 1),
                source.rsplit(
                    "return _Py_HandlePending(tstate);", 1
                )[0]
                + "return 0;"
                + source.rsplit(
                    "return _Py_HandlePending(tstate);", 1
                )[1],
            )
            original_read_text = Path.read_text
            for changed_source in source_mutations:
                assert changed_source != source

                def read_text(path, *args, **kwargs):
                    if path == ceval_path:
                        return changed_source
                    return original_read_text(path, *args, **kwargs)

                with patch.object(Path, "read_text", read_text):
                    try:
                        _periodic_helper_evidence(
                            session, "check_periodics_at_end"
                        )
                    except CacheConstructionError as error:
                        assert "periodic helper body changed" in str(error)
                    else:
                        raise AssertionError(
                            "mutated periodic helper source was accepted"
                        )

            print(json.dumps(variants, sort_keys=True))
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
                "held-out periodic-helper subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result),
            {"CALL_BUILTIN_CLASS", "CALL_ISINSTANCE", "CALL_LIST_APPEND"},
        )


if __name__ == "__main__":
    unittest.main()
