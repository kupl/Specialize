from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingBinaryExtendTests(unittest.TestCase):
    """Exercise 3.14's three-field, guard-only descriptor dispatch."""

    def test_consuming_binary_extend_proves_and_mutations_fail_closed(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-source"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")
        clightgen = Path(os.environ.get(
            "COMPCERT_CLIGHTGEN",
            "/tmp/cris-compcert-switch/_opam/bin/clightgen",
        ))
        coqc = Path(os.environ.get(
            "COMPCERT_COQC",
            "/tmp/cris-compcert-switch/_opam/bin/coqc",
        ))
        if not clightgen.is_file() or not coqc.is_file():
            self.skipTest("CompCert toolchain is unavailable")

        program = textwrap.dedent(
            """
            import json
            import sys
            import tempfile
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.binary_extend_construction import (
                BINARY_EXTEND_CONSTRUCTION_SCHEMA_VERSION,
                build_binary_extend_construction_report,
            )
            from tools.cpython_specialize.binary_extend_relational_ir import (
                build_binary_extend_relational_ir,
            )
            from tools.cpython_specialize.compcert_bridge import (
                CompCertToolchain,
            )
            from tools.cpython_specialize.compcert_evidence_factory import (
                build_guard_selected_compcert_evidence,
                compile_compcert_specialization_artifact,
            )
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
                TrustStatus,
                binary_extend_construction_evidence,
                build_proof_plan,
                instantiate_rocq,
                match_rule,
                normalize_rule,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            project = Path(sys.argv[2])
            output = Path(sys.argv[3])
            toolchain = CompCertToolchain.discover(
                clightgen=Path(sys.argv[4]),
                coqc=Path(sys.argv[5]),
            )
            session = analyze_cpython(root)
            installations = build_installation_report(root)
            rule = extract_from_session(session, "BINARY_OP_EXTEND")
            report = build_binary_extend_construction_report(root)
            evidence = binary_extend_construction_evidence(rule, report)

            assert report.schema_version == BINARY_EXTEND_CONSTRUCTION_SCHEMA_VERSION
            assert report.descriptor_layout_protocol == "guard-only-three-field"
            assert len(report.descriptor_rows) == 14
            assert {row.field_count for row in report.descriptor_rows} == {3}
            assert report.guard_step.exit_primitive == "DEOPT_IF"
            assert report.action_step.error_primitive == "ERROR_IF"
            assert evidence.variant_id == (
                "approved-static-descriptor-dispatch-guard-only-consuming"
            )

            relation = build_binary_extend_relational_ir(
                root,
                construction_report=report,
            )
            assert relation.ready_relation_count == 14
            assert relation.unresolved_relation_count == 0
            with tempfile.TemporaryDirectory() as mutation_directory:
                float_source = (root / "Objects/floatobject.c").read_text()
                changed_float_source = float_source.replace(
                    "return PyFloat_AS_DOUBLE(op);",
                    "return 0.0;",
                    1,
                )
                assert changed_float_source != float_source
                float_override = Path(mutation_directory) / "floatobject.c"
                float_override.write_text(changed_float_source)
                changed_relation = build_binary_extend_relational_ir(
                    root,
                    construction_report=report,
                    source_overrides={
                        "Objects/floatobject.c": float_override,
                    },
                )
            changed_mixed = tuple(
                row for row in changed_relation.rows
                if row.category == "mixed-float-arithmetic"
            )
            assert len(changed_mixed) == 8
            assert all(row.status == "unresolved" for row in changed_mixed)
            assert changed_relation.ready_relation_count == 6

            match = match_rule(rule, construction_evidence=evidence)
            assert match.status is MatchStatus.UNIQUE, match
            assert match.selected_template == "binary.descriptor-table-dispatch.v1"
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=root,
                project_root=project,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=evidence,
            )
            assert bundle.evidence.row_count == 14
            assert bundle.evidence.checked_row_count == 14
            assert bundle.evidence.unresolved_row_count == 0
            assert len(bundle.project_module_sources) == 1
            provisional = build_proof_plan(
                rule,
                construction_evidence=evidence,
                source_root=root,
                installation_report=installations,
                generated_rocq="generated.v",
                kernel_artifact="proof.vo",
                generated_rocq_sha256="test",
                compcert_evidence=bundle.evidence,
                helper_contracts=(),
            )
            generated = instantiate_rocq(
                rule,
                installation_report=installations,
                construction_evidence=evidence,
                fact_provenance_sha256=provisional.fact_provenance_sha256,
                generic_path_ir=provisional.generic_path_ir,
                compcert_evidence=bundle.evidence,
                helper_contracts=(),
            )
            validated = mark_positive_binding_validated(provisional, generated)
            artifact = artifact_for_plan(validated)
            assert artifact is not None
            compiled = compile_compcert_specialization_artifact(
                project_root=project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            assert compiled.kernel_path.is_file()
            staged_construction = (
                output
                / "cris/cpython_binary_extend/generated/"
                "BinaryOpExtendConstructionExtracted.v"
            ).read_text()
            assert "Definition descriptor_count : nat := 14." in (
                staged_construction
            )

            renamed = replace(rule, name="ALPHA_BINARY_EXTEND", opcode=65519)
            assert normalize_rule(
                renamed, construction_evidence=evidence
            ).fingerprint() == normalize_rule(
                rule, construction_evidence=evidence
            ).fingerprint()
            assert match_rule(
                renamed, construction_evidence=evidence
            ).status is MatchStatus.UNIQUE

            mutations = (
                replace(
                    rule,
                    guards=(replace(rule.guards[0], exit_kind="EXIT_IF"),),
                ),
                replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        body=rule.fast_action.body.replace(
                            "DECREF_INPUTS", "MUTATED_CLEANUP"
                        ),
                    ),
                ),
                replace(
                    rule,
                    runtime_effects=(
                        replace(rule.runtime_effects[0], primitive="ERROR_NO_POP"),
                    ),
                ),
            )
            for changed in mutations:
                assert match_rule(
                    changed, construction_evidence=evidence
                ).status is MatchStatus.UNSUPPORTED

            wrong_evidence = replace(
                evidence,
                semantic_digest="0" * 64,
            )
            assert match_rule(
                rule, construction_evidence=wrong_evidence
            ).status is MatchStatus.UNSUPPORTED

            wrong_layout = replace(
                report,
                descriptor_layout_protocol="guard-or-exact-types-seven-field",
            )
            try:
                binary_extend_construction_evidence(rule, wrong_layout)
            except ValueError as error:
                assert "layout" in str(error)
            else:
                raise AssertionError("mutated descriptor layout accepted")

            first = report.descriptor_rows[0]
            wrong_rows = replace(
                report,
                descriptor_rows=(
                    replace(first, action="MUTATED_ACTION"),
                    *report.descriptor_rows[1:],
                ),
            )
            try:
                binary_extend_construction_evidence(rule, wrong_rows)
            except ValueError as error:
                assert "table evidence" in str(error)
            else:
                raise AssertionError("mutated descriptor table accepted")

            wrong_generic_join = replace(
                report,
                generic_step=replace(
                    report.generic_step,
                    success_cleanup_protocol="retained-inputs+cleanup-uops",
                ),
            )
            try:
                binary_extend_construction_evidence(rule, wrong_generic_join)
            except ValueError as error:
                assert "action/contract" in str(error)
            else:
                raise AssertionError(
                    "mismatched descriptor generic/action cleanup accepted"
                )

            wrong_layout_fields = replace(
                report,
                descriptor_layout_fields=(
                    *report.descriptor_layout_fields,
                    "PyTypeObject *unexpected_type;",
                ),
            )
            try:
                binary_extend_construction_evidence(rule, wrong_layout_fields)
            except ValueError as error:
                assert "layout" in str(error)
            else:
                raise AssertionError("mutated descriptor layout fields accepted")

            missing_contract = replace(
                rule,
                fast_action=replace(rule.fast_action, trusted_contract=""),
            )
            assert match_rule(
                missing_contract, construction_evidence=evidence
            ).status is MatchStatus.UNIQUE
            open_plan = build_proof_plan(
                missing_contract, construction_evidence=evidence
            )
            assert open_plan.proof_status is ProofStatus.OPEN
            assert open_plan.trust_status is TrustStatus.CONTRACT_REQUIRED

            print(json.dumps({
                "variant": evidence.variant_id,
                "digest": evidence.semantic_digest,
                "rows": len(report.descriptor_rows),
                "checked_rows": bundle.evidence.checked_row_count,
                "kernel_checked": compiled.kernel_path.is_file(),
                "mutated_float_rows_rejected": len(changed_mixed),
            }, sort_keys=True))
            """
        )
        with tempfile.TemporaryDirectory() as temporary:
            completed = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    program,
                    str(cpython_root),
                    str(repository),
                    temporary,
                    str(clightgen),
                    str(coqc),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=360,
            )
        if completed.returncode != 0:
            self.fail(
                "held-out BINARY_OP_EXTEND subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(result["rows"], 14)
        self.assertEqual(result["checked_rows"], 14)
        self.assertTrue(result["kernel_checked"])
        self.assertEqual(result["mutated_float_rows_rejected"], 8)
        self.assertEqual(
            result["digest"],
            "0367b1d64f20b5804db57700440f4022416a838e9870764f3ceebc540b31046b",
        )


if __name__ == "__main__":
    unittest.main()
