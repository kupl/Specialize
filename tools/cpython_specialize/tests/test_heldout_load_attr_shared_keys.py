from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutLoadAttrSharedKeysTests(unittest.TestCase):
    """Exercise 3.16's replacement of the keys guard by type invalidation."""

    def test_shared_keys_type_invalidation_selects_two_guard_proof(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-fresh-1d90627f"
        cpython_root = Path(os.environ.get("CPYTHON_316_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"CPython 3.16 checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            import tempfile
            from pathlib import Path

            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.load_method_construction import (
                build_load_method_construction_report,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                build_proof_plan,
                instantiate_rocq,
                load_attr_method_construction_evidence,
                match_rule,
            )
            from tools.cpython_specialize.version_invalidation import (
                build_type_invalidation_report,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            invalidation = build_type_invalidation_report(root)
            calls = (
                invalidation.type_invalidation
                .shared_keys_owner_invalidation_calls
            )
            if not calls:
                print(json.dumps({"skip": "no shared-keys protocol"}))
                raise SystemExit(0)
            assert invalidation.schema_version == 4
            assert len(calls) == 1
            assert calls[0].function == "insert_split_key"
            assert calls[0].callee == "_PyType_Modified_Unlocked"
            assert calls[0].arguments == ("type",)

            construction = build_load_method_construction_report(root)
            assert construction.schema_version == 2
            expected = {
                "LOAD_ATTR_METHOD_WITH_VALUES": (
                    "method-with-values-type-version-only",
                    "MethodWithValuesTypeVersionOnly",
                ),
                "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES": (
                    "nondescriptor-with-values-type-version-only",
                    "NondescriptorWithValuesTypeVersionOnly",
                ),
            }
            results = {}
            for name, (variant, kind) in expected.items():
                rule = extract_from_session(session, name)
                item = next(
                    item
                    for item in construction.constructions
                    if item.target_opcode == name
                )
                assert [binding.execution_name for binding in item.cache_bindings] == [
                    "type_version",
                    "descr",
                ]
                assert len(item.execution_guards) == 2
                evidence = load_attr_method_construction_evidence(
                    rule, construction, invalidation
                )
                assert evidence.variant_id == variant
                assert "shared-keys-owner-invalidation" in evidence.stability_protocol
                assert any(
                    "Objects/dictobject.c" in provenance
                    and "shared-keys-owner-type-invalidation" in provenance
                    for provenance in evidence.provenance
                )
                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert dict(match.bindings)["load_attr_method_kind"] == kind
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                generated = instantiate_rocq(
                    rule,
                    construction_evidence=evidence,
                    fact_provenance_sha256=plan.fact_provenance_sha256,
                )
                assert f"InstalledInput {kind}" in generated
                results[name] = variant

            source = (root / "Objects" / "dictobject.c").read_text()
            call = "            _PyType_Modified_Unlocked(type);"
            assert source.count(call) == 1
            with tempfile.TemporaryDirectory() as directory:
                changed = Path(directory) / "dictobject.c"
                changed.write_text(source.replace(call, "            (void)type;"))
                without_edge = build_type_invalidation_report(
                    root, dict_source=changed
                )
            assert not (
                without_edge.type_invalidation
                .shared_keys_owner_invalidation_calls
            )
            rule = extract_from_session(
                session, "LOAD_ATTR_METHOD_WITH_VALUES"
            )
            try:
                load_attr_method_construction_evidence(
                    rule, construction, without_edge
                )
            except ValueError as error:
                assert "lacks shared-keys owning-type invalidation" in str(error)
            else:
                raise AssertionError("missing invalidation edge was accepted")

            print(json.dumps({"skip": None, "results": results}, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            text=True,
            capture_output=True,
            timeout=180,
        )
        self.assertEqual(
            completed.returncode,
            0,
            msg=f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
        )
        result = json.loads(completed.stdout.strip().splitlines()[-1])
        if result["skip"] is not None:
            self.skipTest(result["skip"])
        self.assertEqual(
            set(result["results"]),
            {
                "LOAD_ATTR_METHOD_WITH_VALUES",
                "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
            },
        )


if __name__ == "__main__":
    unittest.main()
