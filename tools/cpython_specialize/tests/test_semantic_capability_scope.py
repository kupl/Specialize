from __future__ import annotations

from dataclasses import replace
import inspect
import unittest

from tools.cpython_specialize.reviewed_atomic_catalog import (
    DEFAULT_ATOMIC_CONTRACT_CATALOG,
)
from tools.cpython_specialize.templates.direct_adapter_semantics import (
    DEFAULT_DIRECT_RENDERER_CAPABILITIES,
)
from tools.cpython_specialize.templates.direct_atomic_semantics import (
    bind_direct_semantic_scope,
)
from tools.cpython_specialize.templates.renderer_terminal_catalog import (
    registered_renderer_terminals,
)
from tools.cpython_specialize.templates.semantic_capability import (
    SemanticCapabilityError,
    load_semantic_capability_scopes,
)
from tools.cpython_specialize.templates.structural_adapter_semantics import (
    DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES,
)
from tools.cpython_specialize.templates.structural_atomic_binding import (
    bind_structural_semantic_scope,
)


class SemanticCapabilityScopeTests(unittest.TestCase):
    def test_catalog_scopes_are_typed_and_renderer_independent(self) -> None:
        semantic_scopes = load_semantic_capability_scopes()
        semantic_ids = {scope.scope_id for scope in semantic_scopes}
        renderer_ids = {
            terminal.terminal_id for terminal in registered_renderer_terminals()
        }
        catalog_scopes = {
            scope
            for entry in DEFAULT_ATOMIC_CONTRACT_CATALOG.entries
            for scope in entry.scopes
        }
        self.assertEqual(catalog_scopes - {"source-effect"}, semantic_ids)
        self.assertFalse(catalog_scopes & renderer_ids)
        self.assertTrue(
            all(scope.startswith("semantic-capability.") for scope in semantic_ids)
        )

    def test_renderer_rename_cannot_change_semantic_scope(self) -> None:
        for capability in (
            DEFAULT_DIRECT_RENDERER_CAPABILITIES[0],
            DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES[0],
        ):
            renamed = replace(
                capability,
                renderer_id="renamed.renderer.terminal.v1",
                capability_id="",
                semantic_sha256="",
            ).with_identity()
            self.assertEqual(
                renamed.semantic_scope_id,
                capability.semantic_scope_id,
            )
            self.assertNotEqual(
                renamed.semantic_sha256,
                capability.semantic_sha256,
            )

    def test_scope_identity_and_atomic_api_fail_closed(self) -> None:
        scope = load_semantic_capability_scopes()[0]
        with self.assertRaises(SemanticCapabilityError):
            replace(scope, semantic_sha256="0" * 64).validate()
        self.assertNotIn(
            "renderer_scope",
            inspect.signature(bind_direct_semantic_scope).parameters,
        )
        self.assertNotIn(
            "renderer_scope",
            inspect.signature(bind_structural_semantic_scope).parameters,
        )

    def test_semantically_shared_scope_does_not_force_one_renderer(self) -> None:
        by_scope: dict[str, list[str]] = {}
        for capability in DEFAULT_DIRECT_RENDERER_CAPABILITIES:
            by_scope.setdefault(capability.semantic_scope_id, []).append(
                capability.renderer_id
            )
        shared = [renderers for renderers in by_scope.values() if len(renderers) > 1]
        self.assertEqual(len(shared), 2)
        self.assertTrue(
            all(
                {"action-deopt" in renderer for renderer in renderers}
                == {False, True}
                for renderers in shared
            )
        )


if __name__ == "__main__":
    unittest.main()

