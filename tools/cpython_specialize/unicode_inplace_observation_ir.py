"""Source-derived observation IR for exact-Unicode in-place addition.

The optimized CPython path uses ``PyUnicode_Append`` while the guard-selected
generic path reaches ``PyUnicode_Concat``.  Their concrete heap executions are
not identical: append may resize its left operand and concat allocates a new
object.  What the specialization exposes after the installer-certified
``STORE_FAST`` is smaller:

* the logical Unicode value is ``left ++ right``;
* the two input stack entries have been consumed;
* the result has been published to the selected local;
* normal control advances over the binary operation and ``STORE_FAST``;
* deterministic overflow and resource failure are observed as exceptions.

This module lowers the two helper bodies independently to that observation.
It is deliberately a source extractor, not a handwritten helper contract:
every accepted semantic component is justified by an ordered C fragment and
the resulting records are content-addressed by the caller.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import re


UNICODE_INPLACE_OBSERVATION_IR_SCHEMA_VERSION = 2
UNICODE_LENGTH_PROJECTION_IR_SCHEMA_VERSION = 1
UNICODE_SEGMENT_PROJECTION_IR_SCHEMA_VERSION = 1
UNICODE_COPY_KERNEL_IR_SCHEMA_VERSION = 1
UNICODE_DATA_LAYOUT_IR_SCHEMA_VERSION = 2
UNICODE_RESIZE_ALLOCATOR_IR_SCHEMA_VERSION = 3
UNICODE_INPLACE_RESOURCE_POLICY = (
    "nonempty-unicode-allocation-may-succeed-or-raise-memory-error.v1"
)
UNICODE_INPLACE_RESOURCE_OUTCOME_SCOPE = (
    "source-derived-inductive-success-or-memory-error"
)
UNICODE_INPLACE_ERROR_OBSERVATION = (
    "exception-kind+error-control;error-edge-stack-local-and-refcount-erased"
)
UNICODE_INPLACE_SUCCESS_OBSERVATION = (
    "logical-unicode-segments+target-local+stack-depth+instruction-pointer"
)


class UnicodeInplaceObservationIRError(ValueError):
    pass


def _strip_comments(source: str) -> str:
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", source, flags=re.DOTALL)


def _normalize(source: str) -> str:
    return re.sub(r"\s+", "", _strip_comments(source))


def _require_ordered(body: str, fragments: tuple[str, ...], owner: str) -> None:
    cursor = 0
    for fragment in fragments:
        position = body.find(fragment, cursor)
        if position < 0:
            raise UnicodeInplaceObservationIRError(
                f"{owner} lost ordered semantic fragment {fragment!r}"
            )
        cursor = position + len(fragment)


@dataclass(frozen=True)
class UnicodeResizeAllocatorIR:
    """Source-derived control/external-call boundary for Unicode resizing.

    This record deliberately separates what CPython's configured C bodies
    establish from the opaque platform allocator semantics.  NULL/success
    control, the default pymalloc copy routes, and the raw route to the
    platform leaf are source facts.  Guarded refinement couples the same
    source-bound external call on both sides and therefore needs no unary
    prefix contract inferred from the spelling ``realloc``.
    """

    schema_version: int
    compact_realloc_callee: str
    noncompact_realloc_callee: str
    allocator_callback: str
    allocator_context: str
    configured_initial_provider: str
    raw_realloc_wrapper: str
    raw_allocator_callback: str
    raw_allocator_context: str
    default_raw_provider: str
    platform_realloc_leaf: str
    default_prefix_routes: tuple[str, ...]
    compact_failure_observation: str
    noncompact_failure_observation: str
    compact_success_updates: tuple[str, ...]
    noncompact_success_updates: tuple[str, ...]
    allocator_dispatch_mutable: bool
    allocator_replacement_api: str
    raw_allocator_replacement_api: str
    raw_zero_size_normalization: str
    raw_oversize_observation: str
    relational_external_call_scope: str
    relational_external_call_policy: str
    resource_outcome_status: str
    raw_realloc_observation_status: str

    def validate(self) -> None:
        if (
            self.schema_version
            != UNICODE_RESIZE_ALLOCATOR_IR_SCHEMA_VERSION
            or self.compact_realloc_callee != "PyObject_Realloc"
            or self.noncompact_realloc_callee != "PyObject_Realloc"
            or self.allocator_callback != "_PyObject.realloc"
            or self.allocator_context != "_PyObject.ctx"
            or self.configured_initial_provider != "_PyObject_Realloc"
            or self.raw_realloc_wrapper != "PyMem_RawRealloc"
            or self.raw_allocator_callback != "_PyMem_Raw.realloc"
            or self.raw_allocator_context != "_PyMem_Raw.ctx"
            or self.default_raw_provider != "_PyMem_RawRealloc"
            or self.platform_realloc_leaf != "realloc"
            or self.default_prefix_routes
            != (
                "same-pymalloc-block",
                "pymalloc-allocate-memcpy-free",
                "raw-realloc-callback",
            )
            or self.compact_failure_observation
            != "null+PyErr_NoMemory+return-null"
            or self.noncompact_failure_observation
            != "null+PyErr_NoMemory+return-minus-one"
            or self.compact_success_updates
            != ("replace-object", "set-length", "write-nul")
            or self.noncompact_success_updates
            != ("replace-data", "set-length", "write-nul")
            or not self.allocator_dispatch_mutable
            or self.allocator_replacement_api
            != "PyMem_SetAllocator(PYMEM_DOMAIN_OBJ)"
            or self.raw_allocator_replacement_api
            != "PyMem_SetAllocator(PYMEM_DOMAIN_RAW)"
            or self.raw_zero_size_normalization != "zero-to-one"
            or self.raw_oversize_observation
            != "greater-than-py-ssize-t-max-to-null"
            or self.relational_external_call_scope
            != "source-bound-object-realloc-callback"
            or self.relational_external_call_policy
            != "same-external-call-execution-witness-parametric"
            or self.resource_outcome_status
            != "source-control-closed-to-success-or-memory-error"
            or self.raw_realloc_observation_status
            != "source-routed-runtime-leaf-opaque-to-refinement"
        ):
            raise UnicodeInplaceObservationIRError(
                "unsupported Unicode resize/allocator boundary"
            )

    def semantic_payload(self) -> dict[str, object]:
        self.validate()
        return asdict(self)

    def semantic_sha256(self) -> str:
        encoded = json.dumps(
            self.semantic_payload(), sort_keys=True, separators=(",", ":")
        ).encode()
        return sha256(encoded).hexdigest()


@dataclass(frozen=True)
class UnicodeValueObservationIR:
    """Helper-independent logical result of one exact-Unicode operation."""

    schema_version: int
    value_domain: str
    empty_left_segments: tuple[str, ...]
    empty_right_segments: tuple[str, ...]
    nonempty_segments: tuple[str, ...]
    length_domain: str
    overflow_predicate: str
    overflow_exception: str
    resource_policy: str
    success_observation: str
    error_observation: str

    def semantic_payload(self) -> dict[str, object]:
        return asdict(self)

    def semantic_sha256(self) -> str:
        encoded = json.dumps(
            self.semantic_payload(), sort_keys=True, separators=(",", ":")
        ).encode()
        return sha256(encoded).hexdigest()


@dataclass(frozen=True)
class UnicodeLengthProjectionIR:
    """Typed arithmetic/control projection extracted from one helper body.

    This record deliberately retains the concrete operators found in C.
    Agreement with the canonical concatenation observation is proved later
    from the generated Clight functions; it is not decided by this parser.
    """

    schema_version: int
    helper_role: str
    overflow_left: str
    overflow_relation: str
    overflow_limit: str
    overflow_limit_operator: str
    overflow_right: str
    result_left: str
    result_operator: str
    result_right: str
    append_strategy_branch: bool

    def validate(self) -> None:
        if (
            self.schema_version
            != UNICODE_LENGTH_PROJECTION_IR_SCHEMA_VERSION
            or self.helper_role not in {"append", "concat", "canonical"}
            or self.overflow_left != "left_length"
            or self.overflow_relation
            not in {">", ">=", "<", "<=", "==", "!="}
            or self.overflow_limit != "maximum_length"
            or self.overflow_limit_operator not in {"+", "-"}
            or self.overflow_right != "right_length"
            or self.result_left != "left_length"
            or self.result_operator not in {"+", "-", "*"}
            or self.result_right != "right_length"
            or self.append_strategy_branch
            != (self.helper_role == "append")
        ):
            raise UnicodeInplaceObservationIRError(
                "unsupported Unicode helper length projection"
            )

    def semantic_payload(self) -> dict[str, object]:
        self.validate()
        return asdict(self)

    def semantic_sha256(self) -> str:
        encoded = json.dumps(
            self.semantic_payload(), sort_keys=True, separators=(",", ":")
        ).encode()
        return sha256(encoded).hexdigest()


def canonical_unicode_length_projection() -> UnicodeLengthProjectionIR:
    projection = UnicodeLengthProjectionIR(
        schema_version=UNICODE_LENGTH_PROJECTION_IR_SCHEMA_VERSION,
        helper_role="canonical",
        overflow_left="left_length",
        overflow_relation=">",
        overflow_limit="maximum_length",
        overflow_limit_operator="-",
        overflow_right="right_length",
        result_left="left_length",
        result_operator="+",
        result_right="right_length",
        append_strategy_branch=False,
    )
    projection.validate()
    return projection


def _extract_length_projection(
    body: str, *, helper_role: str
) -> UnicodeLengthProjectionIR:
    normalized = _normalize(body)
    overflow_matches = tuple(re.finditer(
        r"if\((left_len)(>=|<=|==|!=|>|<)"
        r"(PY_SSIZE_T_MAX)([+-])(right_len)\)\{",
        normalized,
    ))
    result_matches = tuple(re.finditer(
        r"new_len=(left_len)([+\-*])(right_len);",
        normalized,
    ))
    if len(overflow_matches) != 1 or len(result_matches) != 1:
        raise UnicodeInplaceObservationIRError(
            f"{helper_role} length control is missing or ambiguous"
        )
    overflow = overflow_matches[0]
    result = result_matches[0]
    if overflow.start() >= result.start():
        raise UnicodeInplaceObservationIRError(
            f"{helper_role} computes its result before overflow control"
        )
    names = {
        "left_len": "left_length",
        "right_len": "right_length",
        "PY_SSIZE_T_MAX": "maximum_length",
    }
    projection = UnicodeLengthProjectionIR(
        schema_version=UNICODE_LENGTH_PROJECTION_IR_SCHEMA_VERSION,
        helper_role=helper_role,
        overflow_left=names[overflow.group(1)],
        overflow_relation=overflow.group(2),
        overflow_limit=names[overflow.group(3)],
        overflow_limit_operator=overflow.group(4),
        overflow_right=names[overflow.group(5)],
        result_left=names[result.group(1)],
        result_operator=result.group(2),
        result_right=names[result.group(3)],
        append_strategy_branch=helper_role == "append",
    )
    projection.validate()
    return projection


def _require_projected_overflow_block(
    normalized_body: str,
    projection: UnicodeLengthProjectionIR,
    *,
    transfer: str,
    owner: str,
) -> None:
    guard = (
        "if(left_len"
        + projection.overflow_relation
        + "PY_SSIZE_T_MAX"
        + projection.overflow_limit_operator
        + "right_len){"
    )
    starts = tuple(
        match.start()
        for match in re.finditer(re.escape(guard), normalized_body)
    )
    if len(starts) != 1:
        raise UnicodeInplaceObservationIRError(
            f"{owner} projected overflow guard is missing or ambiguous"
        )
    opening = starts[0] + len(guard) - 1
    depth = 0
    closing = None
    for index in range(opening, len(normalized_body)):
        character = normalized_body[index]
        if character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                closing = index
                break
    if closing is None:
        raise UnicodeInplaceObservationIRError(
            f"{owner} projected overflow block is unbalanced"
        )
    block = normalized_body[opening + 1:closing]
    _require_ordered(
        block,
        ("PyErr_SetString(", transfer),
        owner + " overflow block",
    )
    result = (
        "new_len=left_len"
        + projection.result_operator
        + "right_len;"
    )
    result_position = normalized_body.find(result)
    if result_position <= closing:
        raise UnicodeInplaceObservationIRError(
            f"{owner} result length is not computed after overflow control"
        )


def lower_concat_length_projection(
    concat_body: str,
) -> UnicodeLengthProjectionIR:
    return _extract_length_projection(concat_body, helper_role="concat")


def lower_append_length_projection(
    append_body: str,
) -> UnicodeLengthProjectionIR:
    return _extract_length_projection(append_body, helper_role="append")


@dataclass(frozen=True)
class UnicodeCopyLayoutIR:
    left_destination: str
    left_source_offset: str
    left_count: str
    right_destination: str
    right_source_offset: str
    right_count: str
    left_realization: str
    right_realization: str

    def validate(self) -> None:
        expressions = {
            self.left_destination,
            self.left_source_offset,
            self.left_count,
            self.right_destination,
            self.right_source_offset,
            self.right_count,
        }
        if (
            not expressions
            <= {"zero", "left_length", "right_length"}
            or self.left_realization not in {"copied", "preserved-prefix"}
            or self.right_realization != "copied"
        ):
            raise UnicodeInplaceObservationIRError(
                "unsupported Unicode logical segment layout"
            )

    def semantic_payload(self) -> dict[str, object]:
        self.validate()
        return asdict(self)


@dataclass(frozen=True)
class UnicodeSegmentProjectionIR:
    """Logical segment placement extracted from explicit helper copy calls."""

    schema_version: int
    helper_role: str
    strategy_layout: UnicodeCopyLayoutIR | None
    fallback_layout: UnicodeCopyLayoutIR

    def validate(self) -> None:
        if (
            self.schema_version
            != UNICODE_SEGMENT_PROJECTION_IR_SCHEMA_VERSION
            or self.helper_role not in {"append", "concat", "canonical"}
            or (self.strategy_layout is not None)
            != (self.helper_role == "append")
        ):
            raise UnicodeInplaceObservationIRError(
                "unsupported Unicode segment projection"
            )
        if self.strategy_layout is not None:
            self.strategy_layout.validate()
        self.fallback_layout.validate()

    def semantic_payload(self) -> dict[str, object]:
        self.validate()
        return asdict(self)

    def semantic_sha256(self) -> str:
        encoded = json.dumps(
            self.semantic_payload(), sort_keys=True, separators=(",", ":")
        ).encode()
        return sha256(encoded).hexdigest()


def _canonical_copy_layout(
    *, left_realization: str = "copied"
) -> UnicodeCopyLayoutIR:
    layout = UnicodeCopyLayoutIR(
        left_destination="zero",
        left_source_offset="zero",
        left_count="left_length",
        right_destination="left_length",
        right_source_offset="zero",
        right_count="right_length",
        left_realization=left_realization,
        right_realization="copied",
    )
    layout.validate()
    return layout


def canonical_unicode_segment_projection() -> UnicodeSegmentProjectionIR:
    projection = UnicodeSegmentProjectionIR(
        schema_version=UNICODE_SEGMENT_PROJECTION_IR_SCHEMA_VERSION,
        helper_role="canonical",
        strategy_layout=None,
        fallback_layout=_canonical_copy_layout(),
    )
    projection.validate()
    return projection


@dataclass(frozen=True)
class UnicodeDataLayoutIR:
    """Source-derived object layout used by ``PyUnicode_DATA``.

    This is intentionally a structural record rather than a Python-level
    helper contract.  It records the C layout and the three pointer-producing
    branches that are compiled by CompCert.  The currently supported profile
    is CPython's 64-bit, GIL-enabled, non-``Py_TRACE_REFS`` layout; a source or
    build-configuration change fails closed instead of silently reusing it.
    """

    schema_version: int
    pointer_size: int
    gil_disabled: bool
    trace_refs: bool
    object_prefix_fields: tuple[str, ...]
    state_bitfields: tuple[tuple[str, int], ...]
    ascii_fields: tuple[str, ...]
    compact_fields: tuple[str, ...]
    unicode_data_union_fields: tuple[str, ...]
    data_branches: tuple[str, ...]
    little_endian: bool
    struct_sizes: tuple[tuple[str, int], ...]
    field_offsets: tuple[tuple[str, str, int], ...]
    state_bit_layout: tuple[tuple[str, int, int], ...]

    def validate(self) -> None:
        if (
            self.schema_version != UNICODE_DATA_LAYOUT_IR_SCHEMA_VERSION
            or self.pointer_size != 8
            or self.gil_disabled
            or self.trace_refs
            or self.object_prefix_fields
            != ("ob_refcnt_full", "ob_type")
            or self.state_bitfields
            != (
                ("interned", 2),
                ("kind", 3),
                ("compact", 1),
                ("ascii", 1),
                ("statically_allocated", 1),
                ("padding", 24),
            )
            or self.ascii_fields
            != ("PyObject_HEAD", "length", "hash", "state")
            or self.compact_fields != ("_base", "utf8_length", "utf8")
            or self.unicode_data_union_fields
            != ("any", "latin1", "ucs2", "ucs4")
            or self.data_branches
            != (
                "compact-ascii-after-PyASCIIObject",
                "compact-after-PyCompactUnicodeObject",
                "noncompact-data.any",
            )
            or not self.little_endian
            or self.struct_sizes
            != (
                ("PyObject", 16),
                ("PyUnicodeState", 4),
                ("PyASCIIObject", 40),
                ("PyCompactUnicodeObject", 56),
                ("PyUnicodeData", 8),
                ("PyUnicodeObject", 64),
            )
            or self.field_offsets
            != (
                ("PyObject", "ob_refcnt_full", 0),
                ("PyObject", "ob_type", 8),
                ("PyASCIIObject", "ob_base", 0),
                ("PyASCIIObject", "length", 16),
                ("PyASCIIObject", "hash", 24),
                ("PyASCIIObject", "state", 32),
                ("PyCompactUnicodeObject", "_base", 0),
                ("PyCompactUnicodeObject", "utf8_length", 40),
                ("PyCompactUnicodeObject", "utf8", 48),
                ("PyUnicodeObject", "_base", 0),
                ("PyUnicodeObject", "data", 56),
                ("PyUnicodeData", "any", 0),
            )
            or self.state_bit_layout
            != (
                ("interned", 0, 2),
                ("kind", 2, 3),
                ("compact", 5, 1),
                ("ascii", 6, 1),
                ("statically_allocated", 7, 1),
            )
        ):
            raise UnicodeInplaceObservationIRError(
                "unsupported PyUnicode_DATA object layout"
            )

    def semantic_payload(self) -> dict[str, object]:
        self.validate()
        return asdict(self)

    def semantic_sha256(self) -> str:
        encoded = json.dumps(
            self.semantic_payload(), sort_keys=True, separators=(",", ":")
        ).encode()
        return sha256(encoded).hexdigest()


def canonical_unicode_data_layout() -> UnicodeDataLayoutIR:
    layout = UnicodeDataLayoutIR(
        schema_version=UNICODE_DATA_LAYOUT_IR_SCHEMA_VERSION,
        pointer_size=8,
        gil_disabled=False,
        trace_refs=False,
        object_prefix_fields=("ob_refcnt_full", "ob_type"),
        state_bitfields=(
            ("interned", 2),
            ("kind", 3),
            ("compact", 1),
            ("ascii", 1),
            ("statically_allocated", 1),
            ("padding", 24),
        ),
        ascii_fields=("PyObject_HEAD", "length", "hash", "state"),
        compact_fields=("_base", "utf8_length", "utf8"),
        unicode_data_union_fields=("any", "latin1", "ucs2", "ucs4"),
        data_branches=(
            "compact-ascii-after-PyASCIIObject",
            "compact-after-PyCompactUnicodeObject",
            "noncompact-data.any",
        ),
        little_endian=True,
        struct_sizes=(
            ("PyObject", 16),
            ("PyUnicodeState", 4),
            ("PyASCIIObject", 40),
            ("PyCompactUnicodeObject", 56),
            ("PyUnicodeData", 8),
            ("PyUnicodeObject", 64),
        ),
        field_offsets=(
            ("PyObject", "ob_refcnt_full", 0),
            ("PyObject", "ob_type", 8),
            ("PyASCIIObject", "ob_base", 0),
            ("PyASCIIObject", "length", 16),
            ("PyASCIIObject", "hash", 24),
            ("PyASCIIObject", "state", 32),
            ("PyCompactUnicodeObject", "_base", 0),
            ("PyCompactUnicodeObject", "utf8_length", 40),
            ("PyCompactUnicodeObject", "utf8", 48),
            ("PyUnicodeObject", "_base", 0),
            ("PyUnicodeObject", "data", 56),
            ("PyUnicodeData", "any", 0),
        ),
        state_bit_layout=(
            ("interned", 0, 2),
            ("kind", 2, 3),
            ("compact", 5, 1),
            ("ascii", 6, 1),
            ("statically_allocated", 7, 1),
        ),
    )
    layout.validate()
    return layout


def lower_unicode_data_layout(
    *, object_header: str, unicode_header: str, pyconfig: str
) -> UnicodeDataLayoutIR:
    """Recognize the configured C object layout behind ``PyUnicode_DATA``."""

    configuration = re.sub(r"\s+", "", pyconfig)
    if (
        "#defineSIZEOF_VOID_P8" not in configuration
        or "/*#undefPy_GIL_DISABLED*/" not in configuration
        or "/*#undefPy_TRACE_REFS*/" not in configuration
        or "/*#undefWORDS_BIGENDIAN*/" not in configuration
    ):
        raise UnicodeInplaceObservationIRError(
            "unsupported CPython object-layout configuration"
        )

    object_layout = _normalize(object_header)
    _require_ordered(
        object_layout,
        (
            "#elif!defined(Py_GIL_DISABLED)",
            "struct_object{",
            "int64_tob_refcnt_full;",
            "PyTypeObject*ob_type;",
        ),
        "PyObject layout",
    )

    unicode_layout = _normalize(unicode_header)
    _require_ordered(
        unicode_layout,
        (
            "struct_PyUnicodeObject_state{",
            "unsignedintinterned:2;",
            "unsignedintkind:3;",
            "unsignedintcompact:1;",
            "unsignedintascii:1;",
            "unsignedintstatically_allocated:1;",
            "unsignedint:24;",
            "PyObject_HEAD",
            "Py_ssize_tlength;",
            "Py_hash_thash;",
            "_Py_ALIGNED_DEF(4,struct_PyUnicodeObject_state)state;",
            "PyASCIIObject_base;",
            "Py_ssize_tutf8_length;",
            "char*utf8;",
            "PyCompactUnicodeObject_base;",
            "void*any;",
            "Py_UCS1*latin1;",
            "Py_UCS2*ucs2;",
            "Py_UCS4*ucs4;",
            "if(PyUnicode_IS_ASCII(op)){",
            "(_PyASCIIObject_CAST(op)+1)",
            "(_PyCompactUnicodeObject_CAST(op)+1)",
            "data=_PyUnicodeObject_CAST(op)->data.any;",
            "if(PyUnicode_IS_COMPACT(op)){",
            "return_PyUnicode_COMPACT_DATA(op);",
            "return_PyUnicode_NONCOMPACT_DATA(op);",
        ),
        "PyUnicode_DATA layout",
    )
    return canonical_unicode_data_layout()


@dataclass(frozen=True)
class UnicodeCopyKernelIR:
    """Configured source shape of the character-copy kernel.

    The record keeps the semantically relevant parts of the same-kind
    ``memcpy`` and the configured ``_PyUnicode_CONVERT_BYTES`` expansion.
    Unlike the earlier token-presence check, lane permutations and pointer
    advances remain data that can be compiled and compared with a canonical
    kernel by Rocq.
    """

    schema_version: int
    fast_check_maxchar: int
    zero_length_return: int
    same_kind_destination_factors: tuple[str, str]
    same_kind_source_factors: tuple[str, str]
    same_kind_count_factors: tuple[str, str]
    widening_pairs: tuple[tuple[int, int], ...]
    unroll_factor: int
    lane_map: tuple[tuple[int, int], ...]
    source_advance: int
    destination_advance: int
    tail_source_advance: int
    tail_destination_advance: int
    final_return: int

    def validate(self) -> None:
        factor_names = {
            "from_kind",
            "to_kind",
            "from_start",
            "to_start",
            "how_many",
        }
        factors = (
            *self.same_kind_destination_factors,
            *self.same_kind_source_factors,
            *self.same_kind_count_factors,
        )
        if (
            self.schema_version != UNICODE_COPY_KERNEL_IR_SCHEMA_VERSION
            or self.fast_check_maxchar not in {0, 1}
            or self.zero_length_return not in {-1, 0, 1}
            or self.final_return not in {-1, 0, 1}
            or not set(factors) <= factor_names
            or len(self.widening_pairs) != 3
            or any(
                source not in {1, 2, 4}
                or target not in {1, 2, 4}
                or source >= target
                for source, target in self.widening_pairs
            )
            or not 1 <= self.unroll_factor <= 8
            or len(self.lane_map) != self.unroll_factor
            or any(
                not 0 <= destination < self.unroll_factor
                or not 0 <= source < self.unroll_factor
                for destination, source in self.lane_map
            )
            or not 1 <= self.source_advance <= 8
            or not 1 <= self.destination_advance <= 8
            or not 1 <= self.tail_source_advance <= 4
            or not 1 <= self.tail_destination_advance <= 4
        ):
            raise UnicodeInplaceObservationIRError(
                "unsupported Unicode copy-kernel projection"
            )

    def semantic_payload(self) -> dict[str, object]:
        self.validate()
        return asdict(self)

    def semantic_sha256(self) -> str:
        encoded = json.dumps(
            self.semantic_payload(), sort_keys=True, separators=(",", ":")
        ).encode()
        return sha256(encoded).hexdigest()


def canonical_unicode_copy_kernel() -> UnicodeCopyKernelIR:
    kernel = UnicodeCopyKernelIR(
        schema_version=UNICODE_COPY_KERNEL_IR_SCHEMA_VERSION,
        fast_check_maxchar=0,
        zero_length_return=0,
        same_kind_destination_factors=("to_kind", "to_start"),
        same_kind_source_factors=("from_kind", "from_start"),
        same_kind_count_factors=("to_kind", "how_many"),
        widening_pairs=((1, 2), (1, 4), (2, 4)),
        unroll_factor=4,
        lane_map=((0, 0), (1, 1), (2, 2), (3, 3)),
        source_advance=4,
        destination_advance=4,
        tail_source_advance=1,
        tail_destination_advance=1,
        final_return=0,
    )
    kernel.validate()
    return kernel


def lower_unicode_copy_kernel(
    *,
    fast_copy_body: str,
    copy_characters_body: str,
    convert_bytes_macro: str,
) -> UnicodeCopyKernelIR:
    """Extract the configured copy-loop shape without declaring it sound."""

    fast_copy = _normalize(fast_copy_body)
    wrapper = re.search(
        r"_copy_characters\(to,to_start,from,from_start,how_many,([01])\);",
        fast_copy,
    )
    if wrapper is None:
        raise UnicodeInplaceObservationIRError(
            "_PyUnicode_FastCopyCharacters lost its direct configured call"
        )

    copy = _normalize(copy_characters_body)
    zero_return = re.search(
        r"if\(how_many==0\)\{return(-?[0-9]+);\}", copy
    )
    returns = tuple(re.finditer(r"return(-?[0-9]+);", copy))
    memcpy = re.search(
        r"memcpy\(\(char\*\)to_data\+"
        r"([A-Za-z_][A-Za-z0-9_]*)\*([A-Za-z_][A-Za-z0-9_]*),"
        r"\(constchar\*\)from_data\+"
        r"([A-Za-z_][A-Za-z0-9_]*)\*([A-Za-z_][A-Za-z0-9_]*),"
        r"([A-Za-z_][A-Za-z0-9_]*)\*([A-Za-z_][A-Za-z0-9_]*)\);",
        copy,
    )
    pairs = tuple(
        (int(source), int(target))
        for source, target in re.findall(
            r"_PyUnicode_CONVERT_BYTES\(Py_UCS([124]),Py_UCS([124]),",
            copy,
        )
    )
    widening_pairs = tuple(
        pair for pair in pairs if pair[0] < pair[1]
    )
    if (
        zero_return is None
        or not returns
        or memcpy is None
        or len(pairs) != 6
        or len(widening_pairs) != 3
    ):
        raise UnicodeInplaceObservationIRError(
            "_copy_characters has an unresolved copy branch"
        )

    macro = _normalize(convert_bytes_macro.replace("\\\n", ""))
    factor = re.search(r"_Py_SIZE_ROUND_DOWN\(n,([0-9]+)\)", macro)
    lanes = tuple(
        (int(destination), int(source))
        for destination, source in re.findall(
            r"_to\[([0-9]+)\]=\(to_type\)_iter\[([0-9]+)\];",
            macro,
        )
    )
    advances = re.search(
        r"_iter\+=([0-9]+);_to\+=([0-9]+);", macro
    )
    tail = re.search(
        r"while\(_iter<\(_end\)\)"
        r"\*_to(\+\+)=\(to_type\)\*_iter(\+\+);",
        macro,
    )
    if factor is None or advances is None or tail is None:
        raise UnicodeInplaceObservationIRError(
            "_PyUnicode_CONVERT_BYTES expansion is unresolved"
        )
    unroll_factor = int(factor.group(1))
    kernel = UnicodeCopyKernelIR(
        schema_version=UNICODE_COPY_KERNEL_IR_SCHEMA_VERSION,
        fast_check_maxchar=int(wrapper.group(1)),
        zero_length_return=int(zero_return.group(1)),
        same_kind_destination_factors=(memcpy.group(1), memcpy.group(2)),
        same_kind_source_factors=(memcpy.group(3), memcpy.group(4)),
        same_kind_count_factors=(memcpy.group(5), memcpy.group(6)),
        widening_pairs=widening_pairs,
        unroll_factor=unroll_factor,
        lane_map=lanes,
        source_advance=int(advances.group(1)),
        destination_advance=int(advances.group(2)),
        tail_source_advance=len(tail.group(2)) // 2,
        tail_destination_advance=len(tail.group(1)) // 2,
        final_return=int(returns[-1].group(1)),
    )
    kernel.validate()
    return kernel


def _copy_expression(expression: str, *, owner: str) -> str:
    mapping = {
        "0": "zero",
        "left_len": "left_length",
        "right_len": "right_length",
    }
    try:
        return mapping[expression]
    except KeyError as exc:
        raise UnicodeInplaceObservationIRError(
            f"{owner} uses unsupported copy expression {expression!r}"
        ) from exc


def _fast_copy_calls(
    body: str, *, owner: str
) -> tuple[tuple[str, str, str, str, str], ...]:
    normalized = _normalize(body)
    calls = tuple(
        match.groups()
        for match in re.finditer(
            r"_PyUnicode_FastCopyCharacters\("
            r"([^,()]+),([^,()]+),([^,()]+),([^,()]+),([^,()]+)\);",
            normalized,
        )
    )
    if not calls:
        raise UnicodeInplaceObservationIRError(
            f"{owner} has no explicit Unicode copy calls"
        )
    return calls


def _copied_layout(
    calls: tuple[tuple[str, str, str, str, str], ...],
    *,
    target: str,
    owner: str,
) -> UnicodeCopyLayoutIR:
    selected = tuple(call for call in calls if call[0] == target)
    left = tuple(call for call in selected if call[2] == "left")
    right = tuple(call for call in selected if call[2] == "right")
    if len(selected) != 2 or len(left) != 1 or len(right) != 1:
        raise UnicodeInplaceObservationIRError(
            f"{owner} does not have one left and one right copy"
        )
    left_call = left[0]
    right_call = right[0]
    layout = UnicodeCopyLayoutIR(
        left_destination=_copy_expression(
            left_call[1], owner=owner
        ),
        left_source_offset=_copy_expression(
            left_call[3], owner=owner
        ),
        left_count=_copy_expression(left_call[4], owner=owner),
        right_destination=_copy_expression(
            right_call[1], owner=owner
        ),
        right_source_offset=_copy_expression(
            right_call[3], owner=owner
        ),
        right_count=_copy_expression(right_call[4], owner=owner),
        left_realization="copied",
        right_realization="copied",
    )
    layout.validate()
    return layout


def lower_concat_segment_projection(
    concat_body: str,
) -> UnicodeSegmentProjectionIR:
    projection = UnicodeSegmentProjectionIR(
        schema_version=UNICODE_SEGMENT_PROJECTION_IR_SCHEMA_VERSION,
        helper_role="concat",
        strategy_layout=None,
        fallback_layout=_copied_layout(
            _fast_copy_calls(concat_body, owner="PyUnicode_Concat"),
            target="result",
            owner="PyUnicode_Concat",
        ),
    )
    projection.validate()
    return projection


def lower_append_segment_projection(
    append_body: str,
) -> UnicodeSegmentProjectionIR:
    calls = _fast_copy_calls(append_body, owner="PyUnicode_Append")
    inplace = tuple(call for call in calls if call[0] == "*p_left")
    if (
        len(inplace) != 1
        or inplace[0][2] != "right"
    ):
        raise UnicodeInplaceObservationIRError(
            "PyUnicode_Append lost its unique in-place right copy"
        )
    strategy_layout = UnicodeCopyLayoutIR(
        left_destination="zero",
        left_source_offset="zero",
        left_count="left_length",
        right_destination=_copy_expression(
            inplace[0][1], owner="PyUnicode_Append in-place"
        ),
        right_source_offset=_copy_expression(
            inplace[0][3], owner="PyUnicode_Append in-place"
        ),
        right_count=_copy_expression(
            inplace[0][4], owner="PyUnicode_Append in-place"
        ),
        left_realization="preserved-prefix",
        right_realization="copied",
    )
    projection = UnicodeSegmentProjectionIR(
        schema_version=UNICODE_SEGMENT_PROJECTION_IR_SCHEMA_VERSION,
        helper_role="append",
        strategy_layout=strategy_layout,
        fallback_layout=_copied_layout(
            calls,
            target="res",
            owner="PyUnicode_Append allocation",
        ),
    )
    projection.validate()
    return projection


@dataclass(frozen=True)
class UnicodeInplaceMacroObservationIR:
    """Two-instruction observation after the following ``STORE_FAST``."""

    schema_version: int
    value_effect: UnicodeValueObservationIR
    success_stack_delta: int
    success_target: str
    success_instruction_delta: int
    overflow_control: str
    memory_error_control: str
    erased_components: tuple[str, ...]

    def semantic_payload(self) -> dict[str, object]:
        return asdict(self)

    def semantic_sha256(self) -> str:
        encoded = json.dumps(
            self.semantic_payload(), sort_keys=True, separators=(",", ":")
        ).encode()
        return sha256(encoded).hexdigest()


def _canonical_value_observation(
    *, overflow_exception: str,
) -> UnicodeValueObservationIR:
    return UnicodeValueObservationIR(
        schema_version=UNICODE_INPLACE_OBSERVATION_IR_SCHEMA_VERSION,
        value_domain="exact-unicode-character-sequence",
        empty_left_segments=("right",),
        empty_right_segments=("left",),
        nonempty_segments=("left", "right"),
        length_domain=(
            "0 <= left_length,right_length <= PY_SSIZE_T_MAX"
        ),
        overflow_predicate="left_length > PY_SSIZE_T_MAX - right_length",
        overflow_exception=overflow_exception,
        resource_policy=UNICODE_INPLACE_RESOURCE_POLICY,
        success_observation=UNICODE_INPLACE_SUCCESS_OBSERVATION,
        error_observation=UNICODE_INPLACE_ERROR_OBSERVATION,
    )


def lower_concat_value_observation(
    concat_body: str,
) -> UnicodeValueObservationIR:
    """Lower ``PyUnicode_Concat`` from its checked source body."""

    body = _normalize(concat_body)
    projection = lower_concat_length_projection(concat_body)
    lower_concat_segment_projection(concat_body)
    _require_projected_overflow_block(
        body,
        projection,
        transfer="returnNULL;",
        owner="PyUnicode_Concat",
    )
    _require_ordered(
        body,
        (
            "if(ensure_unicode(left)<0)returnNULL;",
            "if(!PyUnicode_Check(right)){",
            "PyObject*empty=_PyUnicode_GetEmpty();",
            "if(left==empty){returnPyUnicode_FromObject(right);}",
            "if(right==empty){returnPyUnicode_FromObject(left);}",
            "left_len=PyUnicode_GET_LENGTH(left);",
            "right_len=PyUnicode_GET_LENGTH(right);",
            "PyErr_SetString(PyExc_OverflowError,",
            "result=PyUnicode_New(new_len,maxchar);",
            "if(result==NULL)returnNULL;",
            "returnresult;",
        ),
        "PyUnicode_Concat",
    )
    exceptions = tuple(re.finditer(
        r"PyErr_SetString\((PyExc_[A-Za-z0-9_]+),", body
    ))
    if len(exceptions) != 1:
        raise UnicodeInplaceObservationIRError(
            "PyUnicode_Concat overflow exception is unresolved"
        )
    return _canonical_value_observation(
        overflow_exception=exceptions[0].group(1)
    )


def lower_unicode_resize_allocator(
    *,
    compact_resize_body: str,
    inplace_resize_body: str,
    object_realloc_body: str,
    set_allocator_body: str,
    set_allocator_unlocked_body: str,
    default_object_realloc_body: str,
    pymalloc_realloc_body: str,
    raw_realloc_body: str,
    default_raw_realloc_body: str,
    configured_with_pymalloc: bool,
) -> UnicodeResizeAllocatorIR:
    """Extract resize control and the exact opaque realloc call boundary.

    The helper bodies are checked independently.  In particular, this does
    not turn a callee name into a prefix-preservation theorem.  The source-
    visible same-block and allocate/copy/free routes plus the raw dispatch are
    recorded as closed.  Relational proof later compares the same callback,
    arguments, and trace parametrically in CompCert's external semantics.
    """

    compact = _normalize(compact_resize_body)
    _require_ordered(
        compact,
        (
            "new_unicode=(PyObject*)PyObject_Realloc(unicode,new_size);",
            "if(new_unicode==NULL){",
            "PyErr_NoMemory();",
            "returnNULL;",
            "unicode=new_unicode;",
            "_PyUnicode_LENGTH(unicode)=length;",
            "PyUnicode_WRITE(PyUnicode_KIND(unicode),PyUnicode_DATA(unicode),"
            "length,0);",
            "returnunicode;",
        ),
        "_PyUnicode_ResizeCompact allocator control",
    )

    inplace = _normalize(inplace_resize_body)
    _require_ordered(
        inplace,
        (
            "data=(PyObject*)PyObject_Realloc(data,new_size);",
            "if(data==NULL){",
            "PyErr_NoMemory();",
            "return-1;",
            "_PyUnicode_DATA_ANY(unicode)=data;",
            "_PyUnicode_LENGTH(unicode)=length;",
            "PyUnicode_WRITE(PyUnicode_KIND(unicode),data,length,0);",
            "return0;",
        ),
        "resize_inplace allocator control",
    )

    object_realloc = _normalize(object_realloc_body)
    _require_ordered(
        object_realloc,
        (
            "if(new_size>(size_t)PY_SSIZE_T_MAX)returnNULL;",
            "return_PyObject.realloc(_PyObject.ctx,ptr,new_size);",
        ),
        "PyObject_Realloc dispatch",
    )

    set_allocator = _normalize(set_allocator_body)
    set_allocator_unlocked = _normalize(set_allocator_unlocked_body)
    if (
        "set_allocator_unlocked(domain,allocator);" not in set_allocator
        or "casePYMEM_DOMAIN_RAW:_PyMem_Raw=*allocator;break;"
        not in set_allocator_unlocked
        or "casePYMEM_DOMAIN_OBJ:_PyObject=*allocator;break;"
        not in set_allocator_unlocked
    ):
        raise UnicodeInplaceObservationIRError(
            "Unicode object realloc callback mutability changed"
        )

    if not configured_with_pymalloc:
        raise UnicodeInplaceObservationIRError(
            "Unicode resize allocator profile requires WITH_PYMALLOC"
        )

    default_realloc = _normalize(default_object_realloc_body)
    _require_ordered(
        default_realloc,
        (
            "if(ptr==NULL){return_PyObject_Malloc(ctx,nbytes);}",
            "if(pymalloc_realloc(state,ctx,&ptr2,ptr,nbytes)){returnptr2;}",
            "returnPyMem_RawRealloc(ptr,nbytes);",
        ),
        "_PyObject_Realloc default provider",
    )

    pymalloc = _normalize(pymalloc_realloc_body)
    _require_ordered(
        pymalloc,
        (
            "*newptr_p=p;",
            "return1;",
            "bp=_PyObject_Malloc(ctx,nbytes);",
            "if(bp!=NULL){",
            "memcpy(bp,p,size);",
            "_PyObject_Free(ctx,p);",
            "*newptr_p=bp;",
            "return1;",
        ),
        "pymalloc_realloc prefix routes",
    )

    raw_realloc = _normalize(raw_realloc_body)
    _require_ordered(
        raw_realloc,
        (
            "if(new_size>(size_t)PY_SSIZE_T_MAX)returnNULL;",
            "return_PyMem_Raw.realloc(_PyMem_Raw.ctx,ptr,new_size);",
        ),
        "PyMem_RawRealloc dispatch",
    )

    default_raw_realloc = _normalize(default_raw_realloc_body)
    _require_ordered(
        default_raw_realloc,
        (
            "if(size==0)size=1;",
            "returnrealloc(ptr,size);",
        ),
        "_PyMem_RawRealloc default provider",
    )

    result = UnicodeResizeAllocatorIR(
        schema_version=UNICODE_RESIZE_ALLOCATOR_IR_SCHEMA_VERSION,
        compact_realloc_callee="PyObject_Realloc",
        noncompact_realloc_callee="PyObject_Realloc",
        allocator_callback="_PyObject.realloc",
        allocator_context="_PyObject.ctx",
        configured_initial_provider="_PyObject_Realloc",
        raw_realloc_wrapper="PyMem_RawRealloc",
        raw_allocator_callback="_PyMem_Raw.realloc",
        raw_allocator_context="_PyMem_Raw.ctx",
        default_raw_provider="_PyMem_RawRealloc",
        platform_realloc_leaf="realloc",
        default_prefix_routes=(
            "same-pymalloc-block",
            "pymalloc-allocate-memcpy-free",
            "raw-realloc-callback",
        ),
        compact_failure_observation="null+PyErr_NoMemory+return-null",
        noncompact_failure_observation=(
            "null+PyErr_NoMemory+return-minus-one"
        ),
        compact_success_updates=(
            "replace-object",
            "set-length",
            "write-nul",
        ),
        noncompact_success_updates=(
            "replace-data",
            "set-length",
            "write-nul",
        ),
        allocator_dispatch_mutable=True,
        allocator_replacement_api=(
            "PyMem_SetAllocator(PYMEM_DOMAIN_OBJ)"
        ),
        raw_allocator_replacement_api=(
            "PyMem_SetAllocator(PYMEM_DOMAIN_RAW)"
        ),
        raw_zero_size_normalization="zero-to-one",
        raw_oversize_observation=(
            "greater-than-py-ssize-t-max-to-null"
        ),
        relational_external_call_scope=(
            "source-bound-object-realloc-callback"
        ),
        relational_external_call_policy=(
            "same-external-call-execution-witness-parametric"
        ),
        resource_outcome_status=(
            "source-control-closed-to-success-or-memory-error"
        ),
        raw_realloc_observation_status=(
            "source-routed-runtime-leaf-opaque-to-refinement"
        ),
    )
    result.validate()
    return result


def lower_append_value_observation(
    append_body: str,
    *,
    resize_body: str,
    resize_copy_body: str,
    compact_resize_body: str,
    inplace_resize_body: str,
    fast_copy_body: str,
    copy_characters_body: str,
    convert_bytes_macro: str,
    modifiable_body: str,
) -> UnicodeValueObservationIR:
    """Lower ``PyUnicode_Append`` through its source-visible buffer effects.

    The auxiliary bodies justify the generic buffer rules used here:
    resizing preserves the old prefix on success, and fast-copy writes the
    selected source interval at the requested destination offset.  Allocation
    identity and failure coupling are intentionally handled by the declared
    resource quotient rather than by a per-helper semantic axiom.
    """

    body = _normalize(append_body)
    projection = lower_append_length_projection(append_body)
    lower_append_segment_projection(append_body)
    _require_projected_overflow_block(
        body,
        projection,
        transfer="gotoerror;",
        owner="PyUnicode_Append",
    )
    _require_ordered(
        body,
        (
            "if(p_left==NULL){",
            "left=*p_left;",
            "if(right==NULL||left==NULL||!PyUnicode_Check(left)||"
            "!PyUnicode_Check(right)){",
            "PyObject*empty=_PyUnicode_GetEmpty();",
            "if(left==empty){Py_DECREF(left);*p_left=Py_NewRef(right);return;}",
            "if(right==empty){return;}",
            "left_len=PyUnicode_GET_LENGTH(left);",
            "right_len=PyUnicode_GET_LENGTH(right);",
            "PyErr_SetString(PyExc_OverflowError,",
            "if(_PyUnicode_IsModifiable(left)&&PyUnicode_CheckExact(right)&&",
            "if(unicode_resize(p_left,new_len)!=0)gotoerror;",
            "res=PyUnicode_New(new_len,maxchar);",
            "if(res==NULL)gotoerror;",
            "Py_DECREF(left);",
            "*p_left=res;",
            "error:Py_CLEAR(*p_left);",
        ),
        "PyUnicode_Append",
    )

    resize = _normalize(resize_body)
    _require_ordered(
        resize,
        (
            "old_length=PyUnicode_GET_LENGTH(unicode);",
            "if(old_length==length)return0;",
            "if(!_PyUnicode_IsModifiable(unicode)){",
            "PyObject*copy=resize_copy(unicode,length);",
            "Py_SETREF(*p_unicode,copy);",
            "if(PyUnicode_IS_COMPACT(unicode)){",
            "PyObject*new_unicode=_PyUnicode_ResizeCompact(unicode,length);",
            "*p_unicode=new_unicode;",
            "returnresize_inplace(unicode,length);",
        ),
        "unicode_resize",
    )

    resize_copy = _normalize(resize_copy_body)
    _require_ordered(
        resize_copy,
        (
            "copy=PyUnicode_New(length,PyUnicode_MAX_CHAR_VALUE(unicode));",
            "copy_length=Py_MIN(length,PyUnicode_GET_LENGTH(unicode));",
            "_PyUnicode_FastCopyCharacters(copy,0,unicode,0,copy_length);",
            "returncopy;",
        ),
        "resize_copy",
    )

    compact_resize = _normalize(compact_resize_body)
    _require_ordered(
        compact_resize,
        (
            "new_unicode=(PyObject*)PyObject_Realloc(unicode,new_size);",
            "if(new_unicode==NULL){",
            "_PyUnicode_LENGTH(unicode)=length;",
            "returnunicode;",
        ),
        "_PyUnicode_ResizeCompact",
    )

    inplace_resize = _normalize(inplace_resize_body)
    _require_ordered(
        inplace_resize,
        (
            "data=(PyObject*)PyObject_Realloc(data,new_size);",
            "if(data==NULL){",
            "_PyUnicode_DATA_ANY(unicode)=data;",
            "_PyUnicode_LENGTH(unicode)=length;",
            "return0;",
        ),
        "resize_inplace",
    )

    lower_unicode_copy_kernel(
        fast_copy_body=fast_copy_body,
        copy_characters_body=copy_characters_body,
        convert_bytes_macro=convert_bytes_macro,
    )

    modifiable = _normalize(modifiable_body)
    _require_ordered(
        modifiable,
        (
            "if(!_PyObject_IsUniquelyReferenced(unicode))return0;",
            "if(PyUnicode_HASH(unicode)!=-1)return0;",
            "if(PyUnicode_CHECK_INTERNED(unicode))return0;",
            "if(!PyUnicode_CheckExact(unicode))return0;",
            "return1;",
        ),
        "_PyUnicode_IsModifiable",
    )

    exceptions = tuple(re.finditer(
        r"PyErr_SetString\((PyExc_[A-Za-z0-9_]+),", body
    ))
    if len(exceptions) != 1:
        raise UnicodeInplaceObservationIRError(
            "PyUnicode_Append overflow exception is unresolved"
        )
    return _canonical_value_observation(
        overflow_exception=exceptions[0].group(1)
    )


def finish_inplace_store_observation(
    value_effect: UnicodeValueObservationIR,
) -> UnicodeInplaceMacroObservationIR:
    return UnicodeInplaceMacroObservationIR(
        schema_version=UNICODE_INPLACE_OBSERVATION_IR_SCHEMA_VERSION,
        value_effect=value_effect,
        success_stack_delta=-2,
        success_target="installer-selected-STORE_FAST-local",
        success_instruction_delta=2,
        overflow_control="python-error-transfer:PyExc_OverflowError",
        memory_error_control="python-error-transfer:PyExc_MemoryError",
        erased_components=(
            "result-object-address",
            "allocator-private-state",
            "resize-vs-copy-choice",
            "reference-count-update-order",
            "temporary-target-local-null",
            "error-edge-stack-and-local-payload",
        ),
    )


def validate_common_inplace_observation(
    fast: UnicodeInplaceMacroObservationIR,
    generic: UnicodeInplaceMacroObservationIR,
) -> str:
    """Return the common semantic hash or reject asymmetric lowering."""

    if fast != generic:
        raise UnicodeInplaceObservationIRError(
            "append and concat do not lower to one observable transition"
        )
    return fast.semantic_sha256()
