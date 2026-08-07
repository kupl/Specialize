from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.cpython_specialize.templates.kernel_binding import (
    KernelBindingError,
    find_dependency_path,
    kernel_dependency_evidence,
    parse_dependency_graph,
)


class KernelBindingTests(unittest.TestCase):
    def test_transitive_generated_module_dependency_is_recorded(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "generated" / "Rule.vo"
            generated.parent.mkdir()
            generated.write_bytes(b"kernel-checked generated theorem")
            (root / "proof").mkdir()
            (root / "proof" / "Family.vo").write_bytes(b"CRIS family proof")
            (root / ".Makefile.coq.d").write_text(
                "./proof/Family.vo: ./proof/Specialized.vo\n"
                "./proof/Specialized.vo: ./generated/Rule.vo\n"
            )
            evidence = kernel_dependency_evidence(
                generated_rocq="generated/Rule.v",
                kernel_artifact="proof/Family.vo",
                project_root=root,
            )
            self.assertEqual(
                evidence.dependency_path,
                (
                    "proof/Family.vo",
                    "proof/Specialized.vo",
                    "generated/Rule.vo",
                ),
            )
            self.assertEqual(len(evidence.generated_kernel_artifact_sha256), 64)
            self.assertEqual(len(evidence.dependency_path_sha256), 64)

    def test_wrong_canonical_slot_fails_closed_even_if_both_files_exist(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "generated"
            generated.mkdir()
            (generated / "CompareOpStrExtracted.vo").write_bytes(b"used")
            (generated / "CompareOpStringExtracted.vo").write_bytes(b"orphan")
            (root / "CompareOpCRISProof.vo").write_bytes(b"family")
            (root / ".Makefile.coq.d").write_text(
                "./CompareOpCRISProof.vo: "
                "./generated/CompareOpStrExtracted.vo\n"
            )
            with self.assertRaisesRegex(
                KernelBindingError, "does not depend on generated theorem"
            ):
                kernel_dependency_evidence(
                    generated_rocq=(
                        "generated/CompareOpStringExtracted.v"
                    ),
                    kernel_artifact="CompareOpCRISProof.vo",
                    project_root=root,
                )

    def test_generated_witness_can_be_the_kernel_target_itself(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "Witness.vo").write_bytes(b"witness")
            (root / ".Makefile.coq.d").write_text("# empty graph is enough\n")
            evidence = kernel_dependency_evidence(
                generated_rocq="Witness.v",
                kernel_artifact="Witness.vo",
                project_root=root,
            )
            self.assertEqual(evidence.dependency_path, ("Witness.vo",))

    def test_rule_certificate_rejects_generated_sibling_dependency(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "family/generated"
            generated.mkdir(parents=True)
            (generated / "Current__artifact_abcd.vo").write_bytes(b"current")
            (generated / "Sibling.vo").write_bytes(b"mutable sibling")
            proof = root / "family/SubscriptRuleCRISProof__artifact_abcd.vo"
            proof.write_bytes(b"rule-local proof")
            (root / ".Makefile.coq.d").write_text(
                "./family/SubscriptRuleCRISProof__artifact_abcd.vo: "
                "./family/generated/Current__artifact_abcd.vo "
                "./family/Header.vo\n"
                "./family/Header.vo: ./family/generated/Sibling.vo\n"
            )
            with self.assertRaisesRegex(
                KernelBindingError, "mutable generated siblings"
            ):
                kernel_dependency_evidence(
                    generated_rocq=(
                        "family/generated/Current__artifact_abcd.v"
                    ),
                    kernel_artifact=(
                        "family/SubscriptRuleCRISProof__artifact_abcd.vo"
                    ),
                    project_root=root,
                )

    def test_rule_certificate_accepts_only_its_generated_theorem(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "family/generated"
            generated.mkdir(parents=True)
            (generated / "Current__artifact_abcd.vo").write_bytes(b"current")
            proof = root / "family/ToBoolRuleCRISProof__artifact_abcd.vo"
            proof.write_bytes(b"rule-local proof")
            (root / ".Makefile.coq.d").write_text(
                "./family/ToBoolRuleCRISProof__artifact_abcd.vo: "
                "./family/generated/Current__artifact_abcd.vo "
                "./family/Semantics.vo\n"
                "./family/Semantics.vo: ./shared/Specialization.vo\n"
            )
            evidence = kernel_dependency_evidence(
                generated_rocq="family/generated/Current__artifact_abcd.v",
                kernel_artifact=(
                    "family/ToBoolRuleCRISProof__artifact_abcd.vo"
                ),
                project_root=root,
            )
            self.assertEqual(
                evidence.dependency_path,
                (
                    "family/ToBoolRuleCRISProof__artifact_abcd.vo",
                    "family/generated/Current__artifact_abcd.vo",
                ),
            )

    def test_rule_certificate_accepts_same_identity_auxiliary(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "family/generated"
            generated.mkdir(parents=True)
            current = generated / "Current__artifact_abcd.vo"
            current.write_bytes(b"current")
            auxiliary = generated / "Installation__artifact_abcd.vo"
            auxiliary.write_bytes(b"immutable auxiliary")
            proof = root / "family/UnpackRuleCRISProof__artifact_abcd.vo"
            proof.write_bytes(b"rule-local proof")
            (root / ".Makefile.coq.d").write_text(
                "./family/UnpackRuleCRISProof__artifact_abcd.vo: "
                "./family/generated/Current__artifact_abcd.vo\n"
                "./family/generated/Current__artifact_abcd.vo: "
                "./family/generated/Installation__artifact_abcd.vo\n"
            )
            evidence = kernel_dependency_evidence(
                generated_rocq="family/generated/Current__artifact_abcd.v",
                kernel_artifact=(
                    "family/UnpackRuleCRISProof__artifact_abcd.vo"
                ),
                project_root=root,
            )
            self.assertEqual(
                evidence.generated_kernel_artifact,
                "family/generated/Current__artifact_abcd.vo",
            )

    def test_make_line_continuations_and_cycles_are_safe(self) -> None:
        graph = parse_dependency_graph(
            "./A.vo: ./B.vo \\\n"
            " ./C.vo\n"
            "./B.vo: ./A.vo\n"
        )
        self.assertEqual(graph["A.vo"], ("B.vo", "C.vo"))
        self.assertEqual(
            find_dependency_path(graph, "A.vo", "C.vo"),
            ("A.vo", "C.vo"),
        )
        self.assertIsNone(find_dependency_path(graph, "A.vo", "Missing.vo"))


if __name__ == "__main__":
    unittest.main()
