from __future__ import annotations

import unittest

from tools.cpython_specialize.installations import (
    _strip_preprocessor_directives,
)


class InstallationPreprocessorTests(unittest.TestCase):
    def test_multiline_macro_is_blanked_without_moving_source_lines(self) -> None:
        source = """#define WRITE(res, field) \\
    do { \\
        if (put(res, #field)) { \\
            return; \\
        } \\
    } while (0)

static void install(void)
{
    specialize(instr, TARGET);
}
"""
        stripped = _strip_preprocessor_directives(source)

        self.assertEqual(stripped.count("\n"), source.count("\n"))
        self.assertNotIn("#field", stripped)
        self.assertNotIn("do {", stripped)
        self.assertIn("static void install(void)", stripped)
        self.assertEqual(stripped.count("{"), 1)
        self.assertEqual(stripped.count("}"), 1)
        self.assertEqual(
            stripped.index("static void install"), source.index("static void install")
        )

    def test_conditional_directives_leave_c_body_visible(self) -> None:
        source = """#ifdef FEATURE
static void install(void) {
    specialize(instr, TARGET);
}
#endif
"""
        stripped = _strip_preprocessor_directives(source)

        self.assertNotIn("#ifdef", stripped)
        self.assertNotIn("#endif", stripped)
        self.assertIn("specialize(instr, TARGET)", stripped)


if __name__ == "__main__":
    unittest.main()
