from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


class CoqProjectGenerationTests(unittest.TestCase):
    def test_repository_makefile_does_not_pass_theory_inventory_to_echo(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        source = (repository / "Makefile").read_text()

        self.assertNotIn("echo $(COQTHEORIES)", source)
        self.assertNotIn("for f in $(COQTHEORIES)", source)
        self.assertIn("-iname '*.v' -printf '%h\\n' | while", source)
        self.assertIn(
            "$(file >_CoqProject,$(COQPROJECT_PREAMBLE))",
            source,
        )
        self.assertIn(
            "$(foreach theory,$(COQTHEORIES),"
            "$(file >>_CoqProject,$(theory)))",
            source,
        )

    def test_make_file_function_handles_inventory_larger_than_arg_max(self) -> None:
        make = shutil.which("make")
        if make is None:
            self.skipTest("GNU Make is not installed")

        # This inventory is deliberately larger than the usual Linux ARG_MAX.
        # It would fail if expanded as `echo $(THEORIES)`, but GNU Make's file
        # function writes it without placing the inventory in a process argv.
        theories = tuple(
            f"sequential/generated/Theory_{index:05d}_{'x' * 64}.v"
            for index in range(25_000)
        )
        self.assertGreater(len(" ".join(theories)), 2_000_000)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            makefile = root / "Makefile"
            makefile.write_text(
                "define PREAMBLE\n-option one\n-option two\nendef\n"
                + "THEORIES := "
                + " ".join(theories)
                + "\nall:\n"
                + "\t$(file >_CoqProject,$(PREAMBLE))\n"
                + "\t$(foreach theory,$(THEORIES),"
                + "$(file >>_CoqProject,$(theory)))\n"
            )
            subprocess.run(
                [make, "--no-print-directory", "-f", str(makefile), "all"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            )

            generated = (root / "_CoqProject").read_text().splitlines()
            self.assertEqual(len(generated), len(theories) + 2)
            self.assertEqual(generated[:2], ["-option one", "-option two"])
            self.assertEqual(generated[2], theories[0])
            self.assertEqual(generated[-1], theories[-1])


if __name__ == "__main__":
    unittest.main()
