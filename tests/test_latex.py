import unittest

from mathclip.latex import (
    format_latex_multiline,
    normalize_ocr_text,
    tidy_math_spacing,
)


class NormalizeOCRTextTests(unittest.TestCase):
    def test_boxed_prose_keeps_the_rest_of_the_formula(self):
        self.assertEqual(
            normalize_ocr_text(
                r"\boxed { U \mathrm { ~ i s ~ o p e n ~ } \iff U \in \tau }"
            ),
            r"\boxed { U \text{ is open } \iff U \in \tau }",
        )

    def test_normalizes_several_prose_groups(self):
        self.assertEqual(
            normalize_ocr_text(r"x\mathrm{~is~closed~}\\\mathrm{~is~nonempty~}"),
            r"x\text{ is closed }\\\text{ is nonempty }",
        )

    def test_keeps_math_fonts_and_ambiguous_groups(self):
        for latex in (
            r"\mathrm{d}x",
            r"x_{\mathrm{max}}",
            r"\mathrm{Re}",
            r"\mathrm{a~b}",
            r"\mathrm{sin~cos}",
            r"\mathrm{~x_1~x_2~}",
            r"\mathrm{~Na~Cl~}",
            r"\mathrm{~is~{o p e n}~}",
            r"\text{is open}",
            r"\\mathrm{~is~open~}",
            r"% \mathrm{~is~open~}",
        ):
            with self.subTest(latex=latex):
                self.assertEqual(normalize_ocr_text(latex), latex)


class FormatLatexMultilineTests(unittest.TestCase):
    def test_single_line_formula_is_unchanged(self):
        src = r"x^2 + y^2 = z^2"
        self.assertEqual(format_latex_multiline(src), src)

    def test_aligned_environment_gets_line_breaks_and_indentation(self):
        src = r"\left\{ \begin{aligned} a &= 1 \\ b &= 2 \\ \end{aligned} \right."
        expected = (
            "\\left\\{\n"
            "\\begin{aligned}\n"
            "  a &= 1 \\\\\n"
            "  b &= 2 \\\\\n"
            "\\end{aligned}\n"
            "\\right."
        )
        self.assertEqual(format_latex_multiline(src), expected)

    def test_matrix_does_not_swallow_first_cell_and_tidies_spacing(self):
        src = (
            r"J _ { f } ( \mathbf { x } ) = \left( \begin{matrix} "
            r"{ \frac { \partial f _ { 1 } } { \partial x _ { 1 } } } & { \dots } \\ "
            r"{ \vdots } & { \ddots } \\ "
            r"\end{matrix} \right) \in \mathbb { R } ^ { m \times n }"
        )
        formatted = format_latex_multiline(src)
        self.assertIn(
            "J_{f} (\\mathbf{x}) = \\left(\n\\begin{matrix}\n  {", formatted
        )
        self.assertIn("\\frac{\\partial f_{1}}{\\partial x_{1}}", formatted)
        self.assertIn("\\in \\mathbb{R}^{m \\times n}", formatted)

    def test_array_keeps_column_spec_and_text_preserves_prose_spaces(self):
        src = r"\begin{array}{c|c} a & b \\ \end{array} \text{ is open }"
        formatted = format_latex_multiline(src)
        self.assertTrue(formatted.startswith("\\begin{array}{c|c}\n  a & b \\\\"))
        self.assertTrue(formatted.endswith("\\text{ is open }"))
        self.assertEqual(
            tidy_math_spacing(r"\partial f _ { 1 } \text{ is open }"),
            r"\partial f_{1} \text{ is open }",
        )
