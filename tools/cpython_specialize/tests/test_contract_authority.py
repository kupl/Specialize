from __future__ import annotations

from dataclasses import dataclass
import unittest

from tools.cpython_specialize.templates.contract_authority import (
    contract_authority_kind,
)


@dataclass(frozen=True)
class _Contract:
    source_contract: str
    semantic_boundary: str


class ContractAuthorityTests(unittest.TestCase):
    def test_authority_classes_do_not_conflate_helpers_and_transitions(self) -> None:
        cases = (
            (_Contract("compcert-clight:" + "a" * 64, "helper-call"),
             "source-derived"),
            (_Contract("trusted:uop:_ACTION", "source-assembled-direct-transition"),
             "reviewed-whole-uop-transition"),
            (_Contract("trusted:macro:ACTION", "source-assembled-specialized-transition"),
             "reviewed-whole-macro-transition"),
            (_Contract("trusted-hybrid:frontier.v1", "source-effect-frontier-1"),
             "reviewed-observation-frontier"),
            (_Contract("trusted:compact-add", "integer-helper-c-fragment"),
             "reviewed-helper-semantics"),
            (_Contract("trusted:profile", "runtime-profile"),
             "reviewed-other"),
        )
        for contract, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(contract_authority_kind(contract), expected)

    def test_helper_classification_comes_from_boundary_not_name(self) -> None:
        self.assertEqual(
            contract_authority_kind(
                _Contract("trusted:_LooksLikeAHelper", "runtime-profile")
            ),
            "reviewed-other",
        )


if __name__ == "__main__":
    unittest.main()
