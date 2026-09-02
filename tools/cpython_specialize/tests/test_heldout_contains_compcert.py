from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest


class HeldoutContainsCompCertTests(unittest.TestCase):
    """Lower the 3.14 consuming dialect without reusing retained cleanup."""

    def test_consuming_membership_shape_selects_distinct_observation(self) -> None:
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
                _extract_route,
                supports_guard_selected_opaque_membership_call,
            )
            from tools.cpython_specialize.contains_op_component_construction import (
                build_contains_op_construction_report,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.generic_path_ir import (
                extract_contains_guard_directed_generic_path,
            )
            from tools.cpython_specialize.opaque_binary_call_compcert import (
                OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION,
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
                assert supports_guard_selected_opaque_membership_call(
                    rule, evidence
                )
                assert compcert_capability(
                    rule, construction_evidence=evidence
                ) == "guard-selected-opaque-binary-call-observation"
                path = extract_contains_guard_directed_generic_path(
                    rule,
                    root,
                    evidence,
                    defer_action_agreement_to_c=True,
                )
                route = _extract_route(
                    cpython_root=root,
                    rule=rule,
                    evidence=evidence,
                    report=report,
                    generic_path=path,
                )
                assert route.result_observation_kind == (
                    OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION
                )
                assert "action-consumes-two" in (
                    route.fast_postlude_source_protocol
                )
                observations[name] = {
                    "inputs": len(rule.fast_action.inputs),
                    "outputs": len(rule.fast_action.outputs),
                    "observation": route.result_observation_kind,
                    "leaf": route.selected_leaf,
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
                "CONTAINS_OP_DICT": {
                    "inputs": 2,
                    "outputs": 1,
                    "observation": "membership-int-consuming",
                    "leaf": "PyDict_Contains",
                },
                "CONTAINS_OP_SET": {
                    "inputs": 2,
                    "outputs": 1,
                    "observation": "membership-int-consuming",
                    "leaf": "_PySet_Contains",
                },
            },
        )

    def test_generated_consuming_error_must_follow_stack_pop(self) -> None:
        from tools.cpython_specialize.generated_tier1_ir import (
            GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
            GeneratedTier1IRError,
            extract_generated_tier1_binary_postlude,
        )

        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-source"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        generated_path = cpython_root / "Python/generated_cases.c.h"
        if not generated_path.is_file():
            self.skipTest(f"held-out generated source not found: {generated_path}")

        source = generated_path.read_text()
        start = source.index("TARGET(CONTAINS_OP_DICT)")
        end = source.index("\n        TARGET(", start + 1)
        target = source[start:end]
        delayed = target.replace(
            "stack_pointer += -2;",
            "/* delayed stack pop */",
            1,
        ).replace(
            "JUMP_TO_LABEL(error);\n                }",
            "JUMP_TO_LABEL(error);\n"
            "                    stack_pointer += -2;\n"
            "                }",
            1,
        )
        self.assertNotEqual(target, delayed)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            copied = root / "Python/generated_cases.c.h"
            copied.parent.mkdir(parents=True)
            copied.write_text(source[:start] + delayed + source[end:])
            with self.assertRaisesRegex(
                GeneratedTier1IRError,
                "stack pop does not precede its error edge",
            ):
                extract_generated_tier1_binary_postlude(
                    cpython_root=root,
                    fast_target="CONTAINS_OP_DICT",
                    generic_target="CONTAINS_OP",
                    fast_action_marker="_CONTAINS_OP_DICT",
                    generic_action_marker="_CONTAINS_OP",
                    canonical_kind=GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
                    canonical_profile="test-consuming-membership",
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert toolchain paths are not configured",
    )
    def test_consuming_membership_reaches_top_kernel(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-source"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            import tempfile
            from pathlib import Path

            from tools.cpython_specialize.compcert_bridge import (
                CompCertToolchain,
            )
            from tools.cpython_specialize.compcert_evidence_factory import (
                build_guard_selected_compcert_evidence,
                compile_compcert_specialization_artifact,
            )
            from tools.cpython_specialize.contains_op_component_construction import (
                build_contains_op_construction_report,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.generated_tier1_ir import (
                GENERATED_CONSUMING_BINARY_POSTLUDE_KIND,
            )
            from tools.cpython_specialize.installations import (
                build_installation_report,
            )
            from tools.cpython_specialize.opaque_binary_call_compcert import (
                OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION,
            )
            from tools.cpython_specialize.templates import (
                build_proof_plan,
                instantiate_rocq,
            )
            from tools.cpython_specialize.templates.evidence import (
                contains_op_construction_evidence,
            )

            root = Path(sys.argv[1])
            project = Path(sys.argv[2])
            toolchain = CompCertToolchain.discover(
                clightgen=Path(sys.argv[3]),
                coqc=Path(sys.argv[4]),
            )
            session = analyze_cpython(root)
            installations = build_installation_report(root)
            report = build_contains_op_construction_report(root)
            results = {}
            with tempfile.TemporaryDirectory() as temp:
                for name in ("CONTAINS_OP_DICT", "CONTAINS_OP_SET"):
                    rule = extract_from_session(session, name)
                    construction = contains_op_construction_evidence(
                        rule, report
                    )
                    output = Path(temp) / name
                    bundle = build_guard_selected_compcert_evidence(
                        cpython_root=root,
                        project_root=project,
                        rule=rule,
                        installation_report=installations,
                        output_dir=output,
                        toolchain=toolchain,
                        construction_evidence=construction,
                        contains_op_report=report,
                    )
                    evidence = bundle.evidence
                    assert evidence.result_observation_kind == (
                        OPAQUE_BINARY_CONSUMING_MEMBERSHIP_INT_OBSERVATION
                    )
                    assert evidence.generated_postlude_ir.canonical_kind == (
                        GENERATED_CONSUMING_BINARY_POSTLUDE_KIND
                    )
                    assert evidence.generated_postlude_ir.fast.error_transfer == (
                        "action-pop-two-before-interpreter-error-unwind"
                    )
                    assert evidence.generated_postlude_ir.generic.error_transfer == (
                        "action-pop-two-before-interpreter-error-unwind"
                    )
                    plan = build_proof_plan(
                        rule,
                        construction_evidence=construction,
                        source_root=root,
                        compcert_evidence=evidence,
                        installation_report=installations,
                        helper_contracts=(),
                    )
                    assert not any(
                        contract.source_contract.startswith("trusted:uop:")
                        for contract in plan.contracts
                    )
                    generated = instantiate_rocq(
                        rule,
                        construction_evidence=construction,
                        installation_report=installations,
                        compcert_evidence=evidence,
                        helper_contracts=(),
                        generic_path_ir=bundle.generic_path,
                    )
                    assert "generated_consuming_membership_postlude" in generated
                    compiled = compile_compcert_specialization_artifact(
                        project_root=project,
                        output_dir=output,
                        rule=rule,
                        generated_source=generated,
                        toolchain=toolchain,
                        rule_evidence=bundle,
                    )
                    results[name] = {
                        "kernel": compiled.kernel_path.is_file(),
                        "contracts": len(plan.contracts),
                    }
            print(json.dumps(results, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [
                sys.executable,
                "-c",
                program,
                str(cpython_root),
                str(repository),
                os.environ["COMPCERT_CLIGHTGEN"],
                os.environ["COMPCERT_COQC"],
            ],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
            timeout=900,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out consuming membership kernel proof failed:\n"
                + completed.stderr
            )
        self.assertEqual(
            json.loads(completed.stdout),
            {
                "CONTAINS_OP_DICT": {"contracts": 3, "kernel": True},
                "CONTAINS_OP_SET": {"contracts": 2, "kernel": True},
            },
        )


if __name__ == "__main__":
    unittest.main()
