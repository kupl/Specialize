from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from tools.cpython_specialize.compcert_receipt_validation import (
    CompCertReceiptDependencyError,
    required_compcert_receipts,
    validate_compcert_receipt_dependencies,
    write_compcert_receipt_dependency_sidecar,
)


def _source(
    *,
    imports: str,
    receipt_definitions: str,
) -> str:
    return f"""From ClightGenerated Require Import {imports}.
Module ExampleExtracted.
  Definition extracted_source_receipt :=
    {receipt_definitions}.
  Theorem extracted_refinement : True.
  Proof. pose proof extracted_source_receipt. exact I. Qed.
  Definition extracted_proof_obligations : True.
  Proof. exact extracted_refinement. Defined.
  Theorem extracted_conditional_contextual_refinement : True.
  Proof. exact extracted_proof_obligations. Qed.
  Theorem extracted_dispatch_matches_generic : True.
  Proof. exact extracted_conditional_contextual_refinement. Qed.
End ExampleExtracted.
"""


class CompCertReceiptValidationTests(unittest.TestCase):
    def test_follows_local_declarations_to_qualified_projection(self) -> None:
        audit = validate_compcert_receipt_dependencies(
            capability="guard-selected-iterator-observation",
            evidence_payload={
                "rocq_certificate_module": "IteratorCertificate",
                "rocq_projection_theorem": "iterator_projection",
            },
            generated_source=_source(
                imports="IteratorCertificate",
                receipt_definitions="IteratorCertificate.iterator_projection",
            ),
        )
        self.assertEqual(
            audit.root_theorem, "extracted_dispatch_matches_generic"
        )
        self.assertEqual(
            audit.receipt_paths,
            ((
                "IteratorCertificate",
                "iterator_projection",
                (
                    "extracted_dispatch_matches_generic",
                    "extracted_conditional_contextual_refinement",
                    "extracted_proof_obligations",
                    "extracted_refinement",
                    "extracted_source_receipt",
                ),
            ),),
        )
        self.assertEqual(
            audit.dependency_sha256, audit.expected_dependency_sha256()
        )

    def test_unqualified_imported_aggregate_theorem_is_accepted(self) -> None:
        audit = validate_compcert_receipt_dependencies(
            capability=(
                "guard-selected-binary-extend-relational-observation"
            ),
            evidence_payload={
                "rocq_aggregate_module": "AllRowsCertificate",
                "rocq_projected_aggregate_theorem": "all_rows_projected",
            },
            generated_source=_source(
                imports="AllRowsCertificate",
                receipt_definitions="all_rows_projected",
            ),
        )
        self.assertEqual(len(audit.receipt_paths), 1)

    def test_comments_and_strings_do_not_fake_a_dependency(self) -> None:
        source = _source(
            imports="IteratorCertificate",
            receipt_definitions='"iterator_projection"',
        ).replace(
            "Theorem extracted_refinement : True.",
            "(* IteratorCertificate.iterator_projection *)\n"
            "  Theorem extracted_refinement : True.",
        )
        with self.assertRaisesRegex(
            CompCertReceiptDependencyError,
            "does not consume required CompCert receipt",
        ):
            validate_compcert_receipt_dependencies(
                capability="guard-selected-iterator-observation",
                evidence_payload={
                    "rocq_certificate_module": "IteratorCertificate",
                    "rocq_projection_theorem": "iterator_projection",
                },
                generated_source=source,
            )

    def test_same_theorem_from_another_module_does_not_satisfy_receipt(
        self,
    ) -> None:
        with self.assertRaisesRegex(
            CompCertReceiptDependencyError,
            "IteratorCertificate.iterator_projection",
        ):
            validate_compcert_receipt_dependencies(
                capability="guard-selected-iterator-observation",
                evidence_payload={
                    "rocq_certificate_module": "IteratorCertificate",
                    "rocq_projection_theorem": "iterator_projection",
                },
                generated_source=_source(
                    imports="IteratorCertificate OtherCertificate",
                    receipt_definitions=(
                        "OtherCertificate.iterator_projection"
                    ),
                ),
            )

    def test_payload_periodic_policy_requires_all_three_relations(self) -> None:
        payload = {
            "rocq_certificate_module": "PeriodicCertificate",
            "rocq_relational_theorem": "periodic_relation",
            "native_payload_rocq_certificate_module": "PayloadCertificate",
            "native_payload_rocq_relational_theorem": "payload_relation",
            "native_payload_rocq_residual_relational_theorem": (
                "residual_relation"
            ),
        }
        receipts = required_compcert_receipts(
            "guard-selected-call-payload-periodic-observation", payload
        )
        self.assertEqual(
            tuple((item.module, item.theorem) for item in receipts),
            (
                ("PeriodicCertificate", "periodic_relation"),
                ("PayloadCertificate", "payload_relation"),
                ("PayloadCertificate", "residual_relation"),
            ),
        )

    def test_missing_payload_residual_relation_fails_closed(self) -> None:
        source = _source(
            imports="PeriodicCertificate PayloadCertificate",
            receipt_definitions=(
                "PeriodicCertificate.periodic_relation /\\ "
                "PayloadCertificate.payload_relation"
            ),
        )
        with self.assertRaisesRegex(
            CompCertReceiptDependencyError,
            "PayloadCertificate.residual_relation",
        ):
            validate_compcert_receipt_dependencies(
                capability=(
                    "guard-selected-call-payload-periodic-observation"
                ),
                evidence_payload={
                    "rocq_certificate_module": "PeriodicCertificate",
                    "rocq_relational_theorem": "periodic_relation",
                    "native_payload_rocq_certificate_module": (
                        "PayloadCertificate"
                    ),
                    "native_payload_rocq_relational_theorem": (
                        "payload_relation"
                    ),
                    "native_payload_rocq_residual_relational_theorem": (
                        "residual_relation"
                    ),
                },
                generated_source=source,
            )

    def test_exact_frame_policy_binds_frame_and_cache_receipts(self) -> None:
        receipts = required_compcert_receipts(
            "guard-selected-call-exact-frame-observation",
            {
                "frame_rocq_certificate_module": "FrameCertificate",
                "frame_rocq_projection_theorem": "frame_projection",
                "rocq_certificate_module": "CacheCertificate",
                "rocq_reachable_guard_heap_theorem": "guard_heap",
                "rocq_reachable_lifecycle_theorem": "lifecycle",
            },
        )
        self.assertEqual(len(receipts), 3)

    def test_unknown_capability_has_no_silent_fallback(self) -> None:
        with self.assertRaisesRegex(
            CompCertReceiptDependencyError,
            "no top-receipt policy",
        ):
            required_compcert_receipts("new-unknown-effect", {})

    def test_sidecar_binds_top_source_and_kernel_artifact(self) -> None:
        audit = validate_compcert_receipt_dependencies(
            capability="guard-selected-iterator-observation",
            evidence_payload={
                "rocq_certificate_module": "IteratorCertificate",
                "rocq_projection_theorem": "iterator_projection",
            },
            generated_source=_source(
                imports="IteratorCertificate",
                receipt_definitions=(
                    "IteratorCertificate.iterator_projection"
                ),
            ),
        )
        with tempfile.TemporaryDirectory() as directory:
            output_dir = Path(directory)
            source_path = output_dir / "Top.v"
            kernel_path = output_dir / "Top.vo"
            source_path.write_bytes(b"source")
            kernel_path.write_bytes(b"kernel")
            sidecar = write_compcert_receipt_dependency_sidecar(
                output_dir=output_dir,
                rule_name="EXAMPLE_RULE",
                audit=audit,
                generated_source_path=source_path,
                generated_kernel_path=kernel_path,
            )
            payload = json.loads(sidecar.read_text())

        self.assertEqual(payload["rule"], "EXAMPLE_RULE")
        self.assertEqual(
            payload["generated_source_sha256"],
            sha256(b"source").hexdigest(),
        )
        self.assertEqual(
            payload["generated_kernel_sha256"],
            sha256(b"kernel").hexdigest(),
        )
        self.assertEqual(
            payload["dependency_sha256"], audit.dependency_sha256
        )


if __name__ == "__main__":
    unittest.main()
