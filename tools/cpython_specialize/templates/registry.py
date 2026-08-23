"""Compatibility view of typed-effect-grammar renderer terminals."""

from __future__ import annotations

from .renderer_terminal_catalog import (
    registered_renderer_witnesses as _materialized_renderer_witnesses,
)
from .schema import ExtractionAdapterSpec


EXTRACTION_ADAPTERS: tuple[ExtractionAdapterSpec, ...] = (
    _materialized_renderer_witnesses()
)


def registered_renderer_witnesses() -> tuple[ExtractionAdapterSpec, ...]:
    return EXTRACTION_ADAPTERS


def registered_extraction_adapters() -> tuple[ExtractionAdapterSpec, ...]:
    """Deprecated name retained for report/test compatibility.

    The returned values are materialized renderer terminals.  Production
    adapter synthesis is owned by :mod:`typed_effect_grammar`.
    """

    return EXTRACTION_ADAPTERS
