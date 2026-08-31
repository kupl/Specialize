from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest


class HeldoutContainsCompCertTests(unittest.TestCase):
    """Do not reuse the retained-input membership bridge for 3.14."""

    def test_consuming_membership_shape_fails_closed(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-source"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            from pathlib import Path

            from tools.cpython_specialize.compcert_evidence_factory import (
                compcert_capability,
            )
            from tools.cpython_specialize.contains_compcert import (
                supports_guard_selected_opaque_membership_call,
            )
            from tools.cpython_specialize.contains_op_component_construction import (
                build_contains_op_construction_report,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.templates.evidence import (
                contains_op_construction_evidence,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_contains_op_construction_report(root)
            observations = {}
            for name in ("CONTAINS_OP_DICT", "CONTAINS_OP_SET"):
                rule = extract_from_session(session, name)
                evidence = contains_op_construction_evidence(rule, report)
                assert len(rule.fast_action.inputs) == 2
                assert len(rule.fast_action.outputs) == 1
                assert "DECREF_INPUTS" in rule.fast_action.body
                assert "ERROR_IF" in rule.fast_action.body
                assert not supports_guard_selected_opaque_membership_call(
                    rule, evidence
                )
                assert compcert_capability(
                    rule, construction_evidence=evidence
                ) is None
                observations[name] = {
                    "inputs": len(rule.fast_action.inputs),
                    "outputs": len(rule.fast_action.outputs),
                }
            print(json.dumps(observations, sort_keys=True))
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
                "held-out membership extraction subprocess failed:\n"
                + completed.stderr
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            result,
            {
                "CONTAINS_OP_DICT": {"inputs": 2, "outputs": 1},
                "CONTAINS_OP_SET": {"inputs": 2, "outputs": 1},
            },
        )


if __name__ == "__main__":
    unittest.main()
