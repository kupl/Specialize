from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
import unittest

from tools.cpython_specialize.templates.macro_effect_ir import (
    StackExtent,
    compose_macro_effect,
    extent_for_size,
)
from tools.cpython_specialize.templates.normalize import (
    NormalizedPart,
    NormalizedSlot,
)


def _slot(size: str = "") -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=False, used=True)


def _part(
    role: str,
    inputs: tuple[NormalizedSlot, ...],
    outputs: tuple[NormalizedSlot, ...],
) -> NormalizedPart:
    return NormalizedPart("uop", role, (), inputs, outputs, (), None)


def _rule(parts, *, inputs: int = 2, outputs: int, origins):
    return SimpleNamespace(
        parts=tuple(parts),
        action=SimpleNamespace(
            kind="uop",
            semantic_boundary="direct-uop",
            input_arity=inputs,
            output_arity=outputs,
            output_origins=tuple(origins),
        ),
    )


class MacroEffectIRTests(unittest.TestCase):
    def test_consuming_and_retained_cleanup_have_one_semantic_effect(self) -> None:
        owned = _slot()
        consuming = _rule(
            (_part("action", (owned, owned), (owned,)),),
            outputs=1,
            origins=("fresh-result",),
        )
        retained = _rule(
            (
                _part("action", (owned, owned), (owned, owned, owned)),
                _part("cleanup-pop", (owned,), ()),
                _part("cleanup-pop", (owned,), ()),
            ),
            outputs=3,
            origins=("fresh-result", "input:0", "input:1"),
        )
        left = compose_macro_effect(consuming)  # type: ignore[arg-type]
        right = compose_macro_effect(retained)  # type: ignore[arg-type]
        self.assertEqual(left.status, "ready")
        self.assertEqual(right.status, "ready")
        assert left.effect is not None and right.effect is not None
        self.assertEqual(left.effect.semantic_sha256, right.effect.semantic_sha256)
        self.assertNotEqual(
            left.effect.source_witness_sha256,
            right.effect.source_witness_sha256,
        )
        self.assertEqual(left.effect.input_extent, StackExtent(constant=2))
        self.assertEqual(left.effect.output_extent, StackExtent(constant=1))
        self.assertEqual(left.effect.cache_read_widths, ())

    def test_cache_read_footprint_is_macro_semantic_but_skip_is_not(self) -> None:
        owned = _slot()
        base = _part("action", (owned, owned), (owned,))
        width_two = _rule(
            (replace(base, cache_widths=(2,)),),
            outputs=1,
            origins=("fresh-result",),
        )
        width_one = _rule(
            (replace(base, cache_widths=(1,)),),
            outputs=1,
            origins=("fresh-result",),
        )
        left = compose_macro_effect(width_two)  # type: ignore[arg-type]
        right = compose_macro_effect(width_one)  # type: ignore[arg-type]
        assert left.effect is not None and right.effect is not None
        self.assertNotEqual(left.effect.semantic_sha256, right.effect.semantic_sha256)
        self.assertEqual(left.effect.cache_read_widths, (2,))

    def test_symbolic_call_cleanup_composes_oparg_group(self) -> None:
        one = _slot()
        args = _slot("oparg")
        rule = _rule(
            (
                _part("action", (one, one, args), (one, one, args)),
                _part("cleanup-pop", (args,), ()),
                _part("cleanup-pop", (one,), ()),
            ),
            inputs=3,
            outputs=3,
            origins=("input:0", "input:1", "input:2"),
        )
        result = compose_macro_effect(rule)  # type: ignore[arg-type]
        self.assertEqual(result.status, "ready", msg=result.diagnostics)
        assert result.effect is not None
        self.assertEqual(
            result.effect.input_extent,
            StackExtent(constant=2, oparg=1),
        )
        self.assertEqual(result.effect.output_extent, StackExtent(constant=1))

    def test_malformed_ownership_and_unknown_sizes_fail_closed(self) -> None:
        owned = _slot()
        before_action = _rule(
            (
                _part("cleanup-pop", (owned,), ()),
                _part("action", (owned, owned), (owned,)),
            ),
            outputs=1,
            origins=("fresh-result",),
        )
        self.assertEqual(
            compose_macro_effect(before_action).status,  # type: ignore[arg-type]
            "rejected",
        )

        incomplete = _rule(
            (_part("action", (owned, owned), (owned,)),),
            outputs=1,
            origins=(),
        )
        result = compose_macro_effect(incomplete)  # type: ignore[arg-type]
        self.assertEqual(result.status, "rejected")
        self.assertIn(
            "direct action output provenance is incomplete",
            result.diagnostics,
        )
        with self.assertRaisesRegex(ValueError, "unsupported symbolic"):
            extent_for_size("argc")


if __name__ == "__main__":
    unittest.main()
