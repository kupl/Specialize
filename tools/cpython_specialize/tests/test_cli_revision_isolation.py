from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path

from tools.cpython_specialize.templates.cli import _revision_isolated_outputs


class RevisionIsolatedOutputTests(unittest.TestCase):
    def test_content_addressed_auxiliary_reference_is_accepted(self) -> None:
        auxiliary = [(Path("generated/Aux.v"), "Module Aux. End Aux.")]
        routed = [
            (
                Path("generated/Main__artifact_deadbeef.v"),
                "From Generated Require Import Aux__artifact_deadbeef.",
            )
        ]

        self.assertTrue(_revision_isolated_outputs(auxiliary, routed))

    def test_canonical_auxiliary_reference_fails_closed(self) -> None:
        auxiliary = [(Path("generated/Aux.v"), "Module Aux. End Aux.")]
        routed = [
            (
                Path("generated/Main__artifact_deadbeef.v"),
                "From Generated Require Import Aux.",
            )
        ]

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            self.assertFalse(_revision_isolated_outputs(auxiliary, routed))
        self.assertIn(
            "revision-isolated output retains canonical auxiliary",
            stderr.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
