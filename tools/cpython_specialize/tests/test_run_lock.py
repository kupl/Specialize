from __future__ import annotations

import multiprocessing
from pathlib import Path
import tempfile
import time
import unittest

from tools.cpython_specialize.templates.run_lock import project_run_lock


def _hold_lock(root: str, ready: multiprocessing.Queue[bool]) -> None:
    with project_run_lock(Path(root)):
        ready.put(True)
        time.sleep(0.4)


class ProjectRunLockTests(unittest.TestCase):
    def test_second_process_waits_for_complete_run_lock(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            ready: multiprocessing.Queue[bool] = multiprocessing.Queue()
            process = multiprocessing.Process(
                target=_hold_lock, args=(temporary, ready)
            )
            process.start()
            self.assertTrue(ready.get(timeout=2))
            started = time.monotonic()
            with project_run_lock(Path(temporary)):
                elapsed = time.monotonic() - started
            process.join(timeout=2)
            self.assertEqual(process.exitcode, 0)
            self.assertGreaterEqual(elapsed, 0.25)


if __name__ == "__main__":
    unittest.main()
