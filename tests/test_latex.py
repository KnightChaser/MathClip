import unittest

from mathclip.latex import format_latex_multiline, normalize_ocr_text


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
