from __future__ import annotations

import unittest

from tools.cpython_specialize.frame_stack_sync import (
    FRAME_STACK_SYNC_SEMANTIC_ID,
    FrameStackSyncError,
    analyze_frame_stack_sync,
)


class FrameStackSyncTests(unittest.TestCase):
    LEGACY = """
        /* _PUSH_FRAME */
        SYNC_SP ( ) ;
        frame = tstate -> current_frame = temp ;
        tstate -> py_recursion_remaining -- ;
        LOAD_SP ( ) ;
        LOAD_IP ( 0 ) ;
    """
    SPLIT = """
        /* _PUSH_FRAME */
        SAVE_STACK ( ) ;
        frame = tstate -> current_frame = temp ;
        tstate -> py_recursion_remaining -- ;
        RELOAD_STACK ( ) ;
        LOAD_IP ( 0 ) ;
    """

    def test_legacy_and_split_spellings_have_one_atomic_semantics(self) -> None:
        legacy = analyze_frame_stack_sync(self.LEGACY)
        split = analyze_frame_stack_sync(self.SPLIT)

        self.assertEqual(legacy.semantic_id, FRAME_STACK_SYNC_SEMANTIC_ID)
        self.assertEqual(split.semantic_id, FRAME_STACK_SYNC_SEMANTIC_ID)
        self.assertEqual(legacy.semantic_sha256, split.semantic_sha256)
        self.assertNotEqual(legacy.source_protocol, split.source_protocol)

    def test_legacy_inline_dispatch_is_the_same_effect(self) -> None:
        evidence = analyze_frame_stack_sync(
            "SYNC_SP ( ) ; DISPATCH_INLINED ( new_frame ) ;",
            scope_to_push_frame=False,
        )
        self.assertEqual(evidence.semantic_id, FRAME_STACK_SYNC_SEMANTIC_ID)
        self.assertEqual(
            evidence.source_protocol,
            "sync-sp-before-inline-dispatch",
        )

    def test_missing_duplicate_mixed_and_reordered_operations_fail_closed(self) -> None:
        mutations = (
            self.SPLIT.replace("RELOAD_STACK ( ) ;", ""),
            self.SPLIT.replace(
                "RELOAD_STACK ( ) ;",
                "RELOAD_STACK ( ) ; RELOAD_STACK ( ) ;",
            ),
            self.SPLIT.replace(
                "SAVE_STACK ( ) ;",
                "SAVE_STACK ( ) ; SYNC_SP ( ) ;",
            ),
            self.SPLIT.replace(
                "SAVE_STACK ( ) ;\n"
                "        frame = tstate -> current_frame = temp ;",
                "frame = tstate -> current_frame = temp ;\n"
                "        SAVE_STACK ( ) ;",
            ),
            self.LEGACY.replace(
                "SYNC_SP ( ) ;\n"
                "        frame = tstate -> current_frame = temp ;",
                "frame = tstate -> current_frame = temp ;\n"
                "        SYNC_SP ( ) ;",
            ),
        )
        for body in mutations:
            with self.subTest(body=body):
                with self.assertRaises(FrameStackSyncError):
                    analyze_frame_stack_sync(body)

    def test_sync_before_push_frame_cannot_mask_missing_local_sync(self) -> None:
        body = "SYNC_SP ( ) ; " + self.SPLIT.replace(
            "SAVE_STACK ( ) ;", ""
        ).replace("RELOAD_STACK ( ) ;", "")
        with self.assertRaises(FrameStackSyncError):
            analyze_frame_stack_sync(body)


if __name__ == "__main__":
    unittest.main()
