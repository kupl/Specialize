from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutCallAllocInit314Tests(unittest.TestCase):
    """Exercise the decoupled 3.14 consuming alloc/init CALL provider."""

    def test_consuming_alloc_init_matches_and_mutations_fail_closed(self) -> None:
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

            from tools.cpython_specialize.call_alloc_init_construction import (
                build_call_alloc_init_construction_report,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                call_alloc_init_construction_evidence,
                instantiate_rocq,
                match_rule,
            )
            from tools.cpython_specialize.templates.capabilities import (
                CALL_ALLOC_INIT_CAPABILITY,
                call_capability,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            rule = extract_from_session(session, "CALL_ALLOC_AND_ENTER_INIT")
            report = build_call_alloc_init_construction_report(root)
            assert report.protocol == "consuming-inline-guards"
            assert call_capability(rule) == CALL_ALLOC_INIT_CAPABILITY
            evidence = call_alloc_init_construction_evidence(rule, report)
            assert evidence.variant_id == "cached-init-frame-entry-consuming"
            match = match_rule(rule, construction_evidence=evidence)
            assert match.status is MatchStatus.UNIQUE, match
            generated = instantiate_rocq(rule, construction_evidence=evidence)
            assert "guard_alloc_init_consuming" in generated
            assert "specialized_call_consuming" in generated

            changed_guard = replace(
                rule.guards[0],
                condition=rule.guards[0].condition + " MUTATED",
            )
            assert match_rule(
                replace(rule, guards=(changed_guard,) + rule.guards[1:]),
                construction_evidence=evidence,
            ).status is MatchStatus.UNSUPPORTED

            for changed in (
                replace(report, protocol="unknown-protocol"),
                replace(report, source_effect_bindings=()),
            ):
                try:
                    call_alloc_init_construction_evidence(rule, changed)
                except ValueError:
                    pass
                else:
                    raise AssertionError("mutated alloc/init evidence accepted")

            print(json.dumps({
                "variant": evidence.variant_id,
                "template": match.selected_template,
                "protocol": report.protocol,
            }, sort_keys=True))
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
                "held-out CALL alloc/init subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(result["variant"], "cached-init-frame-entry-consuming")
        self.assertEqual(result["template"], "call.cached-init-frame-entry.v1")


if __name__ == "__main__":
    unittest.main()
