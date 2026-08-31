from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
from typing import Iterable

from ..ir import SpecializationRule
from ..predicate_semantics import PredicateSemanticBinding
from .normalize import NormalizedRule
from .schema import ContractRequirement, FactProvenance, SourceSpanBinding


FACT_PROVENANCE_SCHEMA_VERSION = 1
SOURCE_DERIVED = "source-derived"
CONTRACT_DERIVED = "contract-derived"

_SOURCE_PATH = re.compile(
    r"^(?P<path>(?:Makefile|"
    r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\."
    r"(?:h\.in|c|h|py)))(?::|$)"
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class FactProvenanceError(ValueError):
    pass


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )


def _sha256_value(value: object) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def fact_provenance_sha256(facts: tuple[FactProvenance, ...]) -> str:
    return _sha256_value([asdict(fact) for fact in facts])


def _safe_source_path(source_root: Path, relative: str) -> Path:
    root = source_root.resolve()
    path = (root / relative).resolve()
    try:
        path.relative_to(root)
    except ValueError as error:
        raise FactProvenanceError(
            f"source provenance escapes the CPython root: {relative}"
        ) from error
    if not path.is_file():
        raise FactProvenanceError(
            f"source provenance file is missing: {relative}"
        )
    return path


def _whole_file_span(source_root: Path, relative: str) -> SourceSpanBinding:
    path = _safe_source_path(source_root, relative)
    content = path.read_bytes()
    lines = content.splitlines(keepends=True)
    return SourceSpanBinding(
        source_file=relative,
        start_line=1,
        end_line=max(1, len(lines)),
        content_sha256=hashlib.sha256(content).hexdigest(),
    )


def _source_file_from_provenance(value: str) -> str:
    match = _SOURCE_PATH.match(value)
    if match is None:
        raise FactProvenanceError(
            f"source-derived evidence has no source file: {value}"
        )
    return match.group("path")


def _source_fact(
    fact_path: str,
    value: object,
    spans: Iterable[SourceSpanBinding],
) -> FactProvenance:
    unique = tuple(
        sorted(set(spans), key=lambda span: (span.source_file, span.start_line))
    )
    if not unique:
        raise FactProvenanceError(
            f"source-derived fact has no source span: {fact_path}"
        )
    return FactProvenance(
        fact_path=fact_path,
        origin=SOURCE_DERIVED,
        value_sha256=_sha256_value(value),
        source_spans=unique,
    )


def build_fact_provenance(
    rule: SpecializationRule,
    nsir: NormalizedRule,
    *,
    contracts: tuple[ContractRequirement, ...],
    source_evidence: tuple[str, ...],
    source_root: Path,
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = (),
) -> tuple[FactProvenance, ...]:
    """Build a conservative field-level proof provenance ledger.

    The first schema hashes complete referenced source files rather than
    guessing token end positions from the cases-generator AST.  A complete
    file is a sound (if coarse) source span: any relevant edit invalidates the
    fact.  Later schemas may narrow spans without weakening this binding.
    """

    primary_span = _whole_file_span(source_root, rule.source.file)
    evidence_spans = tuple(
        _whole_file_span(source_root, _source_file_from_provenance(item))
        for item in source_evidence
    )
    semantic_spans = (primary_span,) + evidence_spans
    facts = [
        _source_fact(
            "rule.payload",
            asdict(rule),
            (primary_span,),
        ),
        _source_fact(
            "rule.source_identity",
            asdict(rule.source),
            (primary_span,),
        ),
        _source_fact("rule.family", rule.family, (primary_span,)),
        _source_fact("rule.deopt", asdict(rule.deopt), (primary_span,)),
        _source_fact(
            "rule.macro_parts",
            [asdict(part) for part in rule.parts],
            (primary_span,),
        ),
        _source_fact(
            "rule.guards",
            [asdict(guard) for guard in rule.guards],
            (primary_span,),
        ),
        _source_fact(
            "rule.fast_action",
            asdict(rule.fast_action),
            (primary_span,),
        ),
        _source_fact(
            "rule.exits",
            [asdict(exit_condition) for exit_condition in rule.exits],
            (primary_span,),
        ),
        _source_fact(
            "rule.runtime_effects",
            [asdict(effect) for effect in rule.runtime_effects],
            (primary_span,),
        ),
        _source_fact(
            "nsir.payload",
            asdict(nsir),
            semantic_spans,
        ),
        _source_fact(
            "nsir.semantic",
            nsir.semantic_dict(),
            semantic_spans,
        ),
        _source_fact(
            "predicate_semantics",
            [asdict(binding) for binding in predicate_semantics],
            semantic_spans,
        ),
    ]
    for index, evidence in enumerate(source_evidence):
        facts.append(
            _source_fact(
                f"source_evidence[{index}]",
                evidence,
                (evidence_spans[index],),
            )
        )
    for requirement in contracts:
        facts.append(
            FactProvenance(
                fact_path=f"contracts[{requirement.contract_id}]",
                origin=CONTRACT_DERIVED,
                value_sha256=_sha256_value(asdict(requirement)),
                contract_id=requirement.contract_id,
            )
        )
    ordered = tuple(sorted(facts, key=lambda fact: fact.fact_path))
    if len({fact.fact_path for fact in ordered}) != len(ordered):
        raise FactProvenanceError("proof fact provenance paths are not unique")
    return ordered


def validate_fact_provenance(
    facts: tuple[FactProvenance, ...],
    *,
    expected_sha256: str,
    source_root: Path,
) -> None:
    """Independently re-hash every recorded source span and ledger entry."""

    validate_fact_provenance_structure(
        facts,
        expected_sha256=expected_sha256,
    )
    for fact in facts:
        if fact.origin != SOURCE_DERIVED:
            continue
        for span in fact.source_spans:
            path = _safe_source_path(source_root, span.source_file)
            lines = path.read_bytes().splitlines(keepends=True)
            if span.end_line > max(1, len(lines)):
                raise FactProvenanceError(
                    f"source span is outside its file: {fact.fact_path}"
                )
            selected = b"".join(lines[span.start_line - 1 : span.end_line])
            if hashlib.sha256(selected).hexdigest() != span.content_sha256:
                raise FactProvenanceError(
                    f"source span content hash changed: {fact.fact_path}"
                )


def validate_fact_provenance_structure(
    facts: tuple[FactProvenance, ...],
    *,
    expected_sha256: str,
) -> None:
    """Validate a ledger without trusting or re-opening its source tree.

    Report replay may happen after the original CPython checkout has gone
    away.  It can still reject malformed, reordered, or internally tampered
    provenance.  Production plan construction additionally calls
    :func:`validate_fact_provenance`, which re-opens every recorded span.
    """

    if not facts:
        raise FactProvenanceError("proof has no field-level fact provenance")
    if _SHA256.fullmatch(expected_sha256) is None:
        raise FactProvenanceError("proof fact provenance has an invalid ledger hash")
    if tuple(sorted(facts, key=lambda fact: fact.fact_path)) != facts:
        raise FactProvenanceError("proof fact provenance is not canonical")
    if len({fact.fact_path for fact in facts}) != len(facts):
        raise FactProvenanceError("proof fact provenance paths are duplicated")
    for fact in facts:
        if not fact.fact_path or _SHA256.fullmatch(fact.value_sha256) is None:
            raise FactProvenanceError(
                f"proof fact has an invalid identity/hash: {fact.fact_path}"
            )
        if fact.origin == SOURCE_DERIVED:
            if fact.contract_id is not None or not fact.source_spans:
                raise FactProvenanceError(
                    f"source-derived fact has an invalid origin binding: {fact.fact_path}"
                )
            if (
                tuple(
                    sorted(
                        fact.source_spans,
                        key=lambda span: (span.source_file, span.start_line),
                    )
                )
                != fact.source_spans
                or len(set(fact.source_spans)) != len(fact.source_spans)
            ):
                raise FactProvenanceError(
                    f"source-derived fact spans are not canonical: {fact.fact_path}"
                )
            for span in fact.source_spans:
                if (
                    not span.source_file
                    or Path(span.source_file).is_absolute()
                    or ".." in Path(span.source_file).parts
                    or span.start_line < 1
                    or span.end_line < span.start_line
                    or _SHA256.fullmatch(span.content_sha256) is None
                ):
                    raise FactProvenanceError(
                        f"source span has an invalid identity/range/hash: {fact.fact_path}"
                    )
        elif fact.origin == CONTRACT_DERIVED:
            if not fact.contract_id or fact.source_spans:
                raise FactProvenanceError(
                    f"contract-derived fact has an invalid origin binding: {fact.fact_path}"
                )
        else:
            raise FactProvenanceError(
                f"proof fact has an unsupported provenance origin: {fact.origin}"
            )
    if fact_provenance_sha256(facts) != expected_sha256:
        raise FactProvenanceError("proof fact provenance ledger hash changed")
