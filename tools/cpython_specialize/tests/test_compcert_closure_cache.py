from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from tools.cpython_specialize.compcert_bridge import CompCertToolchain
from tools.cpython_specialize.compcert_evidence_factory import (
    CompCertEvidenceFactoryError,
    CompCertProjectModuleSource,
    compile_compcert_specialization_artifact,
)


class CompCertClosureCacheTests(unittest.TestCase):
    def _output(self, root: Path, name: str) -> Path:
        output = root / name
        (output / "common").mkdir(parents=True)
        (output / "generated").mkdir()
        return output

    def test_cache_is_content_checked_and_reused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "project"
            specialization = (
                project
                / "CRIS/theories/cpython_common/Specialization.v"
            )
            specialization.parent.mkdir(parents=True)
            specialization.write_text("Definition schema := true.\n")

            log = root / "coqc.log"
            fake_coqc = root / "fake-coqc"
            fake_coqc.write_text(
                "#!/usr/bin/env python3\n"
                "import os\n"
                "from pathlib import Path\n"
                "source = Path(__import__('sys').argv[-1])\n"
                "source.with_suffix('.vo').write_bytes(source.read_bytes())\n"
                "with Path(os.environ['FAKE_COQC_LOG']).open('a') as out:\n"
                "    out.write(str(source) + '\\n')\n"
            )
            fake_coqc.chmod(0o755)
            toolchain = CompCertToolchain(
                clightgen=Path("/bin/true"),
                coqc=fake_coqc,
                version="test-closure-cache",
            )
            generated = (
                "From CRIS.cpython_common Require Import Specialization.\n"
                "Definition generated := schema.\n"
            )
            rule = SimpleNamespace(name="CACHE_TEST")
            cache = root / "cache"

            with patch.dict(
                os.environ,
                {
                    "CRIS_COMPCERT_CLOSURE_CACHE": str(cache),
                    "FAKE_COQC_LOG": str(log),
                },
            ):
                first = compile_compcert_specialization_artifact(
                    project_root=project,
                    output_dir=self._output(root, "first"),
                    rule=rule,
                    generated_source=generated,
                    toolchain=toolchain,
                )
                first_lines = log.read_text().splitlines()
                self.assertEqual(len(first_lines), 2)
                self.assertTrue(
                    first_lines[0].endswith(
                        "/cris/cpython_common/Specialization.v"
                    )
                )

                manifest, = cache.glob("*/vo-sha256.manifest")
                # Older cache writers could repeat one physical module under
                # two logical import paths.  An identical duplicate is safe.
                manifest.write_text(
                    manifest.read_text() + manifest.read_text().splitlines()[0]
                    + "\n"
                )
                second = compile_compcert_specialization_artifact(
                    project_root=project,
                    output_dir=self._output(root, "second"),
                    rule=rule,
                    generated_source=generated,
                    toolchain=toolchain,
                )
                second_lines = log.read_text().splitlines()
                self.assertEqual(len(second_lines), 3)
                self.assertTrue(
                    second_lines[-1].endswith("/CACHE_TESTCompCertExtracted.v")
                )
                self.assertEqual(
                    first.specialization_kernel_sha256,
                    second.specialization_kernel_sha256,
                )

                cached_kernel, = cache.glob(
                    "*/cris/cpython_common/Specialization.vo"
                )
                cached_kernel.write_bytes(b"corrupt")
                compile_compcert_specialization_artifact(
                    project_root=project,
                    output_dir=self._output(root, "third"),
                    rule=rule,
                    generated_source=generated,
                    toolchain=toolchain,
                )
                third_lines = log.read_text().splitlines()
                self.assertEqual(len(third_lines), 5)
                self.assertTrue(
                    third_lines[-2].endswith(
                        "/cris/cpython_common/Specialization.v"
                    )
                )

    def test_source_specific_construction_overrides_canonical_module(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "project"
            specialization = (
                project
                / "CRIS/theories/cpython_common/Specialization.v"
            )
            specialization.parent.mkdir(parents=True)
            specialization.write_text("Definition schema := true.\n")
            canonical = (
                project
                / "sequential/cpython_binary_extend/generated/"
                "BinaryOpExtendConstructionExtracted.v"
            )
            canonical.parent.mkdir(parents=True)
            canonical.write_text("Definition descriptor_count := 40.\n")

            fake_coqc = root / "fake-coqc"
            fake_coqc.write_text(
                "#!/usr/bin/env python3\n"
                "from pathlib import Path\n"
                "source = Path(__import__('sys').argv[-1])\n"
                "source.with_suffix('.vo').write_bytes(source.read_bytes())\n"
            )
            fake_coqc.chmod(0o755)
            toolchain = CompCertToolchain(
                clightgen=Path("/bin/true"),
                coqc=fake_coqc,
                version="test-source-specific-construction",
            )
            generated = (
                "From CRIS.cpython_common Require Import Specialization.\n"
                "From CRIS.cpython_binary_extend.generated Require Import "
                "BinaryOpExtendConstructionExtracted.\n"
                "Definition generated := schema.\n"
            )
            source = "Definition descriptor_count := 14.\n"
            module_source = CompCertProjectModuleSource(
                logical_prefix="CRIS.cpython_binary_extend.generated",
                module="BinaryOpExtendConstructionExtracted",
                source=source,
                source_sha256=__import__("hashlib").sha256(
                    source.encode()
                ).hexdigest(),
            )
            evidence = SimpleNamespace(
                project_module_sources=(module_source,)
            )

            with self.assertRaisesRegex(
                CompCertEvidenceFactoryError,
                "source-specific construction module",
            ):
                compile_compcert_specialization_artifact(
                    project_root=project,
                    output_dir=self._output(root, "missing-evidence"),
                    rule=SimpleNamespace(name="BINARY_OP_EXTEND"),
                    generated_source=generated,
                    toolchain=toolchain,
                )

            output = self._output(root, "source-specific")
            compile_compcert_specialization_artifact(
                project_root=project,
                output_dir=output,
                rule=SimpleNamespace(name="BINARY_OP_EXTEND"),
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=evidence,
            )
            staged = (
                output
                / "cris/cpython_binary_extend/generated/"
                "BinaryOpExtendConstructionExtracted.v"
            )
            self.assertEqual(staged.read_text(), source)


if __name__ == "__main__":
    unittest.main()
