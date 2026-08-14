from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json


FRAME_STACK_SYNC_SCHEMA_VERSION = 1
FRAME_STACK_SYNC_SEMANTIC_ID = "cpython.frame-stack-sync.v1"


class FrameStackSyncError(ValueError):
    """The source no longer establishes the reviewed frame-stack protocol."""


@dataclass(frozen=True)
class FrameStackSyncEvidence:
    """Name-independent evidence for synchronizing across a frame switch.

    CPython's cases generator gives ``SYNC_SP``, ``SAVE_STACK``, and
    ``RELOAD_STACK`` the same ``sync_sp`` instruction property.  The source
    protocols are not textually identical, so we additionally validate that
    their operations surround the frame switch in the required order.
    """

    schema_version: int
    semantic_id: str
    semantic_sha256: str
    source_protocol: str
    ordered_operations: tuple[str, ...]


def _semantic_sha256() -> str:
    payload = {
        "schema_version": FRAME_STACK_SYNC_SCHEMA_VERSION,
        "semantic_id": FRAME_STACK_SYNC_SEMANTIC_ID,
        "effect": "save-old-frame-stack; switch-frame; load-new-frame-stack",
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _unique_position(body: str, fragment: str) -> int:
    if body.count(fragment) != 1:
        raise FrameStackSyncError(
            f"expected exactly one frame-stack operation {fragment!r}"
        )
    return body.index(fragment)


def analyze_frame_stack_sync(
    body: str,
    *,
    scope_to_push_frame: bool = True,
) -> FrameStackSyncEvidence:
    """Recognize one reviewed source spelling of frame-stack synchronization.

    Newer CPython saves the old frame's stack pointer, changes
    ``current_frame``, and reloads the new frame's stack pointer.  Older
    revisions use ``SYNC_SP`` before either the explicit switch or the
    ``DISPATCH_INLINED`` boundary.  All accepted spellings denote the same
    atomic semantic effect; missing, mixed, duplicated, or reordered
    operations fail closed.
    """

    push_marker = "/* _PUSH_FRAME */"
    if scope_to_push_frame:
        if body.count(push_marker) != 1:
            raise FrameStackSyncError(
                "expected exactly one _PUSH_FRAME source region"
            )
        body = body[body.index(push_marker) :]

    sync = "SYNC_SP ( )"
    save = "SAVE_STACK ( )"
    reload = "RELOAD_STACK ( )"
    switch = "frame = tstate -> current_frame = temp"
    decrement = "tstate -> py_recursion_remaining --"
    load_ip = "LOAD_IP ( 0 )"
    dispatch = "DISPATCH_INLINED ("

    has_sync = sync in body
    has_split = save in body or reload in body
    if has_sync and has_split:
        raise FrameStackSyncError("mixed frame-stack synchronization protocols")

    if has_split:
        operations = (save, switch, decrement, reload, load_ip)
        positions = tuple(_unique_position(body, item) for item in operations)
        if positions != tuple(sorted(positions)):
            raise FrameStackSyncError(
                "SAVE_STACK/RELOAD_STACK no longer bracket the frame switch"
            )
        protocol = "save-reload-around-explicit-frame-switch"
    elif has_sync:
        sync_position = _unique_position(body, sync)
        if switch in body:
            operations = (sync, switch, decrement, load_ip)
            positions = (
                sync_position,
                *(_unique_position(body, item) for item in operations[1:]),
            )
            protocol = "sync-sp-before-explicit-frame-switch"
        elif dispatch in body:
            operations = (sync, dispatch)
            positions = (sync_position, _unique_position(body, dispatch))
            protocol = "sync-sp-before-inline-dispatch"
        else:
            raise FrameStackSyncError(
                "SYNC_SP is not tied to a reviewed frame-switch boundary"
            )
        if positions != tuple(sorted(positions)):
            raise FrameStackSyncError(
                "SYNC_SP no longer precedes the frame-switch boundary"
            )
    else:
        raise FrameStackSyncError("frame-stack synchronization is missing")

    return FrameStackSyncEvidence(
        schema_version=FRAME_STACK_SYNC_SCHEMA_VERSION,
        semantic_id=FRAME_STACK_SYNC_SEMANTIC_ID,
        semantic_sha256=_semantic_sha256(),
        source_protocol=protocol,
        ordered_operations=operations,
    )

