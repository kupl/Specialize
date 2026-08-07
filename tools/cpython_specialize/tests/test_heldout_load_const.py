from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutLoadConstTests(unittest.TestCase):
    """Exercise the producer-selected LOAD_CONST family in isolation."""

    def test_load_const_template_proves_and_mutations_fail_closed(self) -> None:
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
            from tools.cpython_specialize.ir import UopPart
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                instantiate_rocq,
                load_const_construction_evidence,
                match_rule,
                normalize_rule,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            names = ("LOAD_CONST_IMMORTAL", "LOAD_CONST_MORTAL")
            rules = {name: extract_from_session(session, name) for name in names}
            evidence = {
                name: load_const_construction_evidence(rule, session)
                for name, rule in rules.items()
            }
            results = {}
            for name, rule in rules.items():
                item_evidence = evidence[name]
                match = match_rule(rule, construction_evidence=item_evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == (
                    "load-const.producer-selected-stackref.v1"
                )
                provisional = build_proof_plan(
                    rule,
                    construction_evidence=item_evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                generated = instantiate_rocq(
                    rule,
                    construction_evidence=item_evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                )
                validated = mark_positive_binding_validated(
                    provisional, generated
                )
                assert validated.positive_binding_validation_status == "passed"
                artifact = artifact_for_plan(validated)
                assert artifact is not None

                renamed = replace(rule, name="ALPHA_LOAD_CONST", opcode=65535)
                assert (
                    normalize_rule(
                        renamed, construction_evidence=item_evidence
                    ).fingerprint()
                    == normalize_rule(
                        rule, construction_evidence=item_evidence
                    ).fingerprint()
                )
                assert match_rule(
                    renamed, construction_evidence=item_evidence
                ).status is MatchStatus.UNIQUE
                assert "ALPHA_LOAD_CONST" in instantiate_rocq(
                    renamed, construction_evidence=item_evidence
                )

                renamed_uop = "_ALPHA_LOAD_CONST_ACTION"
                renamed_parts = tuple(
                    replace(part, name=renamed_uop)
                    if isinstance(part, UopPart)
                    else part
                    for part in rule.parts
                )
                alpha_uop = replace(
                    rule,
                    parts=renamed_parts,
                    fast_action=replace(
                        rule.fast_action,
                        uop=renamed_uop,
                        trusted_contract=f"trusted:uop:{renamed_uop}",
                    ),
                )
                assert (
                    normalize_rule(
                        alpha_uop, construction_evidence=item_evidence
                    ).fingerprint()
                    == normalize_rule(
                        rule, construction_evidence=item_evidence
                    ).fingerprint()
                )
                assert match_rule(
                    alpha_uop, construction_evidence=item_evidence
                ).status is MatchStatus.UNIQUE
                instantiate_rocq(alpha_uop, construction_evidence=item_evidence)

                results[name] = {
                    "variant": item_evidence.variant_id,
                    "artifact": artifact.generated_rocq,
                    "theorem": validated.positive_refinement_theorem,
                }

            immortal = rules["LOAD_CONST_IMMORTAL"]
            mortal = rules["LOAD_CONST_MORTAL"]
            mutations = (
                replace(
                    immortal,
                    fast_action=replace(
                        immortal.fast_action,
                        body=immortal.fast_action.body.replace(
                            "assert ( _Py_IsImmortal ( obj ) ) ;", ""
                        ),
                    ),
                ),
                replace(
                    mortal,
                    fast_action=replace(
                        mortal.fast_action,
                        body=mortal.fast_action.body.replace(
                            "PyStackRef_FromPyObjectNewMortal",
                            "PyStackRef_FromPyObjectImmortal",
                        ),
                    ),
                ),
                replace(
                    immortal,
                    fast_action=replace(
                        immortal.fast_action,
                        body=immortal.fast_action.body.replace(
                            "FRAME_CO_CONSTS , oparg",
                            "FRAME_CO_NAMES , oparg",
                        ),
                    ),
                ),
                replace(
                    mortal,
                    fast_action=replace(
                        mortal.fast_action,
                        outputs=mortal.fast_action.outputs + ("extra",),
                    ),
                ),
            )
            for changed in mutations:
                assert match_rule(
                    changed,
                    construction_evidence=evidence[changed.name],
                ).status is MatchStatus.UNSUPPORTED

            changed_evidence = replace(
                evidence["LOAD_CONST_IMMORTAL"],
                producer_consumer_protocol="mutated-rewrite-protocol",
            )
            assert match_rule(
                immortal, construction_evidence=changed_evidence
            ).status is MatchStatus.UNSUPPORTED

            missing_contract = replace(
                mortal,
                fast_action=replace(mortal.fast_action, trusted_contract=""),
            )
            assert match_rule(
                missing_contract,
                construction_evidence=evidence["LOAD_CONST_MORTAL"],
            ).status is MatchStatus.UNIQUE
            missing_plan = build_proof_plan(
                missing_contract,
                construction_evidence=evidence["LOAD_CONST_MORTAL"],
            )
            assert missing_plan.proof_status is ProofStatus.OPEN
            assert missing_plan.trust_status is TrustStatus.CONTRACT_REQUIRED

            generic_part = session.analysis.instructions["LOAD_CONST"].parts[0]
            tokens = list(generic_part.body.tokens())
            originals = [token.text for token in tokens]
            try:
                for token in tokens:
                    if token.text == "LOAD_CONST_IMMORTAL":
                        object.__setattr__(token, "text", "LOAD_CONST_MORTAL")
                    elif token.text == "LOAD_CONST_MORTAL":
                        object.__setattr__(token, "text", "LOAD_CONST_IMMORTAL")
                try:
                    load_const_construction_evidence(immortal, session)
                except ValueError:
                    pass
                else:
                    raise AssertionError("reversed producer branch was accepted")
            finally:
                for token, original in zip(tokens, originals):
                    object.__setattr__(token, "text", original)

            print(json.dumps(results, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            check=True,
            capture_output=True,
            text=True,
            timeout=180,
        )
        result = json.loads(completed.stdout)
        self.assertEqual(
            {item["variant"] for item in result.values()},
            {"immortal-stackref", "mortal-stackref"},
        )
        self.assertEqual(
            {item["artifact"] for item in result.values()},
            {
                "sequential/cpython_load_const/generated/LoadConstImmortalExtracted.v",
                "sequential/cpython_load_const/generated/LoadConstMortalExtracted.v",
            },
        )


if __name__ == "__main__":
    unittest.main()
