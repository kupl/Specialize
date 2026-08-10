from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.cpython_specialize.research_evaluation import (
    ResearchEvaluationError,
    build_research_evaluation,
)
from tools.cpython_specialize.templates.manifest import (
    _implementation_hash,
    canonical_json,
    sha256_file,
    sha256_text,
)


class ResearchEvaluationTests(unittest.TestCase):
    def _write(self, root: Path, name: str, payload: object) -> str:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        return name

    def _receipt(
        self,
        *,
        report_path: Path,
        identity_key: str,
        identity: str,
        implementation_hash: str,
    ) -> dict[str, object]:
        result: dict[str, object] = {
            "schema_version": 1,
            "result_id": "",
            "status": "verified",
            identity_key: identity,
            "source_commit": "c" * 40,
            "proof_implementation_sha256": implementation_hash,
            "report": report_path.as_posix(),
            "report_sha256": sha256_file(report_path),
        }
        result["result_id"] = sha256_text(canonical_json(result))
        return result

    def test_two_revisions_and_three_guard_families_complete(self) -> None:
        with tempfile.TemporaryDirectory(prefix="research-evaluation-") as tmp:
            root = Path(tmp)
            (root / "Makefile").write_text("")
            implementation_hash = _implementation_hash(root)
            development = {
                "plans": [
                    {
                        "opcode": "REUSED",
                        "proof_status": "proved",
                        "template_id": "pure.exact-compact-int-binary.v1",
                        "rocq_backend": "backend",
                        "obligations": ["refinement"],
                        "positive_refinement_theorem": "old_theorem",
                        "generated_kernel_artifact": "old.vo",
                        "generated_kernel_artifact_sha256": "1" * 64,
                        "kernel_dependency_path": "old.deps",
                        "kernel_dependency_path_sha256": "2" * 64,
                    }
                ]
            }
            development_path = self._write(root, "development.json", development)
            rq1_config = []
            for index in range(2):
                run_id = f"run-{index}"
                report = {
                    "run_manifest": {
                        "run_id": run_id,
                        "proof_implementation_sha256": implementation_hash,
                    },
                    "extraction_status": {"ok": 1},
                    "match_status": {"unique": 1},
                    "proof_status": {"proved": 1},
                    "trust_status": {"trusted-contracts-used": 1},
                    "plans": [
                        {
                            "opcode": "REUSED",
                            "proof_status": "proved",
                            "template_id": "pure.exact-compact-int-binary.v1",
                            "rocq_backend": "backend",
                            "obligations": ["refinement"],
                            "positive_refinement_theorem": "new_theorem",
                            "generated_kernel_artifact": "new.vo",
                            "generated_kernel_artifact_sha256": "3" * 64,
                            "kernel_dependency_path": "new.deps",
                            "kernel_dependency_path_sha256": "4" * 64,
                        }
                    ],
                }
                report_name = self._write(root, f"final-{index}.json", report)
                freeze = {
                    "freeze_id": f"freeze-{index}",
                    "proof_implementation_sha256": implementation_hash,
                    "adaptation_summary": "recorded adaptation",
                    "changed_files": ["proof.py"],
                }
                freeze_name = self._write(root, f"freeze-{index}.json", freeze)
                final_evaluation = {
                    "adaptation_kind": "infrastructure-assisted",
                    "held_out_source_commit": "c" * 40,
                    "held_out_report_sha256": sha256_file(root / report_name),
                    "freeze_id": freeze["freeze_id"],
                    "evaluation_id": f"final-evaluation-{index}",
                }
                final_evaluation_name = self._write(
                    root, f"final-evaluation-{index}.json", final_evaluation
                )
                zero = {
                    "first_run": True,
                    "adaptation_kind": "zero-touch",
                    "registry_modified_since_freeze": False,
                    "held_out_source_version": f"version-{index}",
                    "held_out_source_commit": "c" * 40,
                    "evaluation_id": f"zero-{index}",
                    "metrics": {
                        "discovery_complete": True,
                        "held_out_discovered": 1,
                        "held_out_reported": 1,
                        "eligible_changed_or_new_denominator": 1,
                        "zero_touch_proved_count": 1,
                        "zero_touch_proof_rate": 1.0,
                        "zero_touch_failure_region_count": 0,
                        "extraction_status": {"ok": 1},
                        "match_status": {"unique": 1},
                        "proof_status": {"proved": 1},
                        "trust_status": {"trusted-contracts-used": 1},
                    },
                }
                zero_name = self._write(root, f"zero-{index}.json", zero)
                receipt_name = self._write(
                    root,
                    f"replay-{index}.json",
                    self._receipt(
                        report_path=root / report_name,
                        identity_key="run_id",
                        identity=run_id,
                        implementation_hash=implementation_hash,
                    ),
                )
                rq1_config.append(
                    {
                        "label": f"revision-{index}",
                        "zero_touch_evaluation": zero_name,
                        "final_evaluation": final_evaluation_name,
                        "final_report": report_name,
                        "final_freeze": freeze_name,
                        "replay_result": receipt_name,
                    }
                )

            rq2_config = []
            for index, template_id in enumerate(
                (
                    "pure.exact-compact-int-binary.v1",
                    "load-attr.class.v1",
                    "call.python-function-frame-entry.v1",
                )
            ):
                report_id = f"guard-{index}"
                mutation_id = "a" * 64
                mutation_evidence = {
                    "kernel_status": "passed",
                    "evidence_id": "b" * 64,
                    "theorem": "Safe.relaxation",
                    "kernel_artifact_sha256": "c" * 64,
                }
                mutation = {
                    "mutation_id": mutation_id,
                    "status": "safe-relaxation" if index == 0 else "guard-necessary",
                    "template_id": template_id,
                    "original_predicate": "exact",
                    "mutated_predicate": "subtype",
                    "evidence": mutation_evidence,
                }
                mutations = [mutation]
                if index == 1:
                    mutations.append(
                        {
                            **mutation,
                            "mutation_id": "d" * 64,
                            "mutated_predicate": "deleted",
                        }
                    )
                guard = {
                    "report_id": report_id,
                    "proof_implementation_sha256": implementation_hash,
                    "source_version": f"version-{index}",
                    "source_commit": "c" * 40,
                    "rules_total": 1,
                    "rules_with_guard_nsir": 1,
                    "rules_without_guard_nsir": 0,
                    "guard_conjunct_count": 1,
                    # A single guard conjunct may legitimately produce more
                    # than one exhaustive relaxation candidate.
                    "mutation_count": len(mutations),
                    "mutation_coverage": 1.0,
                    "original_guard_status": {"guard-sufficient": 1},
                    "mutation_status": {"guard-necessary": 1},
                    "runtime_status": {"not-assessed": 1},
                    "original_runtime_status": {"not-assessed": 1},
                    "runtime_confirmed_bug_count": 0,
                    "false_acceptance_count": 0,
                    "safe_generalization_count": 1 if index == 0 else 0,
                    "safe_generalization_recommendations": (
                        [
                            {
                                "maximal_proven_relaxations": [
                                    {"mutation_id": mutation_id}
                                ]
                            }
                        ]
                        if index == 0
                        else []
                    ),
                    "mutations": mutations,
                }
                guard_name = self._write(root, f"guard-{index}.json", guard)
                replay_name = self._write(
                    root,
                    f"guard-replay-{index}.json",
                    self._receipt(
                        report_path=root / guard_name,
                        identity_key="guard_analysis_report_id",
                        identity=report_id,
                        implementation_hash=implementation_hash,
                    ),
                )
                rq2_config.append(
                    {
                        "label": f"guard-revision-{index}",
                        "guard_report": guard_name,
                        "replay_result": replay_name,
                    }
                )
                if index == 0:
                    patch_name = "guard.patch"
                    (root / patch_name).write_text("diff --git a/x b/x\n")
                    manifest = {
                        "materialization_id": "d" * 64,
                        "guard_report_id": report_id,
                        "mutation_id": mutation_id,
                        "opcode": "REUSED",
                        "adapter_id": "adapter.v1",
                        "source_commit": "c" * 40,
                        "proof": {
                            "status": "safe-relaxation",
                            "evidence_id": mutation_evidence["evidence_id"],
                            "theorem": mutation_evidence["theorem"],
                            "kernel_artifact_sha256": mutation_evidence[
                                "kernel_artifact_sha256"
                            ],
                        },
                        "realized_predicate": {
                            "original": mutation["original_predicate"],
                            "mutated": mutation["mutated_predicate"],
                        },
                    }
                    manifest_name = self._write(root, "guard-manifest.json", manifest)
                    ab_evaluation = {
                        "evaluation_id": "e" * 64,
                        "status": "behavior-preserved-fast-path-extended",
                        "bug_classification": False,
                        "upstream_ready": False,
                        "path_evidence": {
                            "evidence_kind": "family-counters",
                            "new_domain": "subtype",
                        },
                        "observation_equivalence": {"status": "passed"},
                        "performance": {
                            "interpretation": "measurement-only-no-upstream-claim",
                            "patched_over_baseline": {"domain": 0.9},
                        },
                    }
                    ab_name = self._write(root, "guard-ab.json", ab_evaluation)
                    runtime_validation = {
                        "label": "pinned runtime validation",
                        "guard_report": guard_name,
                        "entries": [
                            {
                                "patch_manifest": manifest_name,
                                "patch": patch_name,
                                "ab_evaluation": ab_name,
                            }
                        ],
                    }

            config = {
                "schema_version": 2,
                "development_report": development_path,
                "rq1": rq1_config,
                "rq2": rq2_config,
                "safe_relaxation_runtime_validation": runtime_validation,
            }
            config_name = self._write(root, "config.json", config)
            with patch(
                "tools.cpython_specialize.research_evaluation."
                "validate_guard_analysis_report",
                return_value=[],
            ), patch(
                "tools.cpython_specialize.research_evaluation."
                "validate_guard_patch_manifest"
            ), patch(
                "tools.cpython_specialize.research_evaluation."
                "validate_guard_ab_evaluation"
            ):
                evaluation = build_research_evaluation(
                    Path(config_name), project_root=root
                )
                self.assertTrue(evaluation["all_completion_conditions_met"])
                self.assertEqual(len(evaluation["rq1"]), 2)
                self.assertEqual(
                    evaluation["rq1"][0]["theorem_dependency_reuse_count"], 1
                )
                runtime = evaluation["safe_relaxation_runtime_validation"]
                self.assertEqual(runtime["runtime_validated_count"], 1)
                self.assertEqual(runtime["coverage"], 1.0)

                config["safe_relaxation_runtime_validation"]["entries"] = []
                self._write(root, "config.json", config)
                with self.assertRaisesRegex(
                    ResearchEvaluationError, "runtime evidence is empty"
                ):
                    build_research_evaluation(Path(config_name), project_root=root)

    def test_bad_replay_digest_fails_closed(self) -> None:
        with self.assertRaisesRegex(ResearchEvaluationError, "digest mismatch"):
            from tools.cpython_specialize.research_evaluation import (
                _validate_replay_receipt,
            )

            _validate_replay_receipt(
                {
                    "status": "verified",
                    "run_id": "run",
                    "report_sha256": "a" * 64,
                    "proof_implementation_sha256": "f" * 64,
                    "result_id": "bad",
                },
                {
                    "run_manifest": {
                        "run_id": "run",
                        "proof_implementation_sha256": "f" * 64,
                    }
                },
                "a" * 64,
                "f" * 64,
            )


if __name__ == "__main__":
    unittest.main()
