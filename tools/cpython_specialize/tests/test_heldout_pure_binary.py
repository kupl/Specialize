from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutPureBinaryTests(unittest.TestCase):
    """Exercise the 3.14 consuming-uop dialect in an isolated interpreter.

    CPython's analyzer modules are loaded from the checkout under analysis and
    retain module-global state.  Keeping this revision in a subprocess avoids
    making the result depend on whether the 3.15 fixture ran first.
    """

    def test_consuming_templates_extract_match_and_fail_closed(self) -> None:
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
            from tools.cpython_specialize.installations import (
                build_installation_report,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                build_proof_plan,
                generic_operation_evidence,
                instantiate_rocq,
                match_rule,
                normalize_rule,
            )
            from tools.cpython_specialize.legacy_rocq_codegen import CodegenError

            root = Path(sys.argv[1])
            names = tuple(
                f"BINARY_OP_{operation}_{domain}"
                for domain in ("INT", "FLOAT")
                for operation in ("ADD", "MULTIPLY", "SUBTRACT")
            )
            session = analyze_cpython(root)
            installations = build_installation_report(root)
            rules = {
                name: extract_from_session(session, name) for name in names
            }
            evidence = {
                name: generic_operation_evidence(rule, installations)
                for name, rule in rules.items()
            }
            templates = {}
            features = {}
            for name, rule in rules.items():
                result = match_rule(rule, evidence[name])
                assert result.status is MatchStatus.UNIQUE, (name, result)
                templates[name] = result.selected_template
                normalized = normalize_rule(rule, evidence[name])
                features[name] = normalized.action.semantic_features
                generated = instantiate_rocq(rule, evidence[name], installations)
                assert "extracted_conditional_contextual_refinement" in generated
                if name.endswith("_INT"):
                    assert "ExactIntBinaryTemplate.Instance" in generated
                    assert (
                        "ExactIntBinaryTemplate."
                        "conditional_contextual_refinement" in generated
                    )
                else:
                    assert "ExactFloatBinaryTemplate.Instance" in generated
                    assert (
                        "ExactFloatBinaryTemplate."
                        "conditional_contextual_refinement" in generated
                    )

            int_rule = rules["BINARY_OP_ADD_INT"]
            int_evidence = evidence[int_rule.name]
            float_rule = rules["BINARY_OP_ADD_FLOAT"]
            float_evidence = evidence[float_rule.name]

            mutations = {
                "weakened-guard": replace(
                    int_rule,
                    guards=(
                        replace(int_rule.guards[0], predicate="PyLong_Check"),
                        *int_rule.guards[1:],
                    ),
                ),
                "helper-swap": replace(
                    int_rule,
                    fast_action=replace(
                        int_rule.fast_action, helper="_PyLong_Subtract"
                    ),
                ),
                "operation-mismatch": replace(
                    int_rule,
                    fast_action=replace(
                        int_rule.fast_action, semantic_operation="subtract"
                    ),
                ),
                "missing-close": replace(
                    int_rule,
                    fast_action=replace(
                        int_rule.fast_action,
                        body=int_rule.fast_action.body.replace(
                            "PyStackRef_CLOSE", "PyStackRef_RELEASE"
                        ),
                    ),
                ),
                "wrong-output-arity": replace(
                    int_rule,
                    fast_action=replace(
                        int_rule.fast_action,
                        outputs=int_rule.fast_action.outputs + ("extra",),
                    ),
                ),
                "missing-allocation-effect": replace(
                    int_rule, runtime_effects=()
                ),
            }
            for label, changed in mutations.items():
                result = match_rule(changed, int_evidence)
                assert result.status is MatchStatus.UNSUPPORTED, (label, result)

            float_missing_consume = replace(
                float_rule,
                fast_action=replace(
                    float_rule.fast_action,
                    body=float_rule.fast_action.body.replace(
                        "_PyFloat_FromDouble_ConsumeInputs",
                        "_PyFloat_FromDouble_Unknown",
                    ),
                ),
            )
            assert (
                match_rule(float_missing_consume, float_evidence).status
                is MatchStatus.UNSUPPORTED
            )

            missing_contract = replace(
                int_rule,
                fast_action=replace(int_rule.fast_action, trusted_contract=""),
            )
            assert match_rule(missing_contract, int_evidence).status is MatchStatus.UNIQUE
            assert (
                build_proof_plan(missing_contract, generic_evidence=int_evidence)
                .proof_status
                is ProofStatus.OPEN
            )
            try:
                instantiate_rocq(missing_contract, int_evidence, installations)
            except CodegenError:
                pass
            else:
                raise AssertionError("missing trusted contract reached code generation")

            print(json.dumps({"templates": templates, "features": features}))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out extraction subprocess failed:\n"
                + completed.stderr
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result["templates"].values()),
            {
                "pure.exact-int-consuming-binary.v1",
                "pure.exact-float-consuming-binary.v1",
            },
        )
        self.assertEqual(
            result["features"]["BINARY_OP_ADD_INT"], ["close-input"]
        )
        self.assertEqual(
            result["features"]["BINARY_OP_ADD_FLOAT"],
            ["consume-inputs-helper"],
        )


if __name__ == "__main__":
    unittest.main()
