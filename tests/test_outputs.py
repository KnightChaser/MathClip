import unittest

from mathclip.outputs import UnicodeFidelity, to_markdown, to_unicode


class ClipboardOutputTests(unittest.TestCase):
    def test_markdown_math_delimiters(self):
        latex = r"U \in \tau"
        self.assertEqual(to_markdown(latex), r"$U \in \tau$")
        self.assertEqual(to_markdown(latex, block=True), "$$\n" + latex + "\n$$")

    def test_exact_unicode_uses_symbols_and_preserves_prose_spaces(self):
        result = to_unicode(r"U\text{ is open }\iff U\in\tau")
        self.assertIs(result.fidelity, UnicodeFidelity.EXACT)
        self.assertEqual(result.text, "U is open ⟺U∈τ")
        self.assertFalse(result.warnings)

    def test_blackboard_bold_copy_preserves_the_glyph(self):
        result = to_unicode(r"x\in\mathbb{R}")
        self.assertIs(result.fidelity, UnicodeFidelity.EXACT)
        self.assertEqual(result.text, "x∈ℝ")

    def test_layout_losses_have_warnings_and_an_explicit_approximation(self):
        result = to_unicode(r"\boxed{\frac{x^2}{\sqrt{y}}}")
        self.assertIs(result.fidelity, UnicodeFidelity.APPROXIMATE)
        self.assertEqual(result.text, "(x²)/(√(y))")
        self.assertEqual(len(result.warnings), 4)

    def test_unsupported_constructs_do_not_return_partial_output(self):
        for latex in (
            r"a+\unknown{b}",
            r"a+\begin{matrix}1&2\\3&4\end{matrix}",
            r"a+\frac{x}",
            r"a+\sqrt [3]{x}",
            r"a+\text{unclosed",
            "{{" * 1100 + "x",
        ):
            with self.subTest(latex=latex[:60]):
                result = to_unicode(latex)
                self.assertIs(result.fidelity, UnicodeFidelity.UNSUPPORTED)
                self.assertEqual(result.text, "")
                self.assertTrue(result.warnings)
