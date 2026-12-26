#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Pruebas del verificador de conversiones LaTeX."""

from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from verify_conversion import fCoverage, fMain, fMaskInlineLiterals


class VerifyConversionTests(unittest.TestCase):
  def setUp(self) -> None:
    self.temporary_directory = tempfile.TemporaryDirectory()
    self.root = Path(self.temporary_directory.name)
    self.workdir = self.root / "trabajo"
    vPages = self.workdir / "pages"
    vPages.mkdir(parents=True)
    (vPages / "page-0001.txt").write_text(
      "Capítulo uno Texto fiel de la página", encoding="utf-8"
    )
    dManifest = {
      "pages": [
        {
          "page": 1,
          "selected_text": "pages/page-0001.txt",
          "warnings": [],
        }
      ]
    }
    (self.workdir / "manifest.json").write_text(
      json.dumps(dManifest), encoding="utf-8"
    )

  def tearDown(self) -> None:
    self.temporary_directory.cleanup()

  def mRunValidator(self, pLatex: str, *pArguments: str) -> tuple[int, str]:
    vPath = self.root / "libro.tex"
    vPath.write_text(pLatex, encoding="utf-8")
    vStandardOutput = StringIO()
    vStandardError = StringIO()
    with redirect_stdout(vStandardOutput), redirect_stderr(vStandardError):
      vResult = fMain([str(self.workdir), str(vPath), *pArguments])
    return vResult, vStandardOutput.getvalue() + vStandardError.getvalue()

  def test_accepts_balanced_document_and_ignores_literal_markdown(self) -> None:
    vResult, vOutput = self.mRunValidator(
      r"""\documentclass{book}
\begin{document}
% source-page: 1; method: ocr; confidence: 97.50
\chapter{Capítulo uno}
Texto fiel de la página.
\begin{lstlisting}
# No es un encabezado Markdown
```
\end{lstlisting}
\end{document}
""",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 0, vOutput)

  def test_coverage_includes_code_inside_literal_environment(self) -> None:
    vSource = "LOOP MOVE BNE LOOP"
    vTarget = r"""\begin{lstlisting}
LOOP: MOVE
BNE LOOP
\end{lstlisting}"""
    self.assertEqual(fCoverage(vSource, vTarget), 1.0)

  def test_coverage_counts_source_text_after_a_percent_sign(self) -> None:
    # En la página de un libro «%» es un carácter más: si se descartara lo
    # que le sigue, esta omisión pasaría por cobertura completa.
    vSource = "El compilador alcanza el 85% de aciertos en la memoria."
    vTarget = r"\documentclass{book}\begin{document}El compilador alcanza el 85\%"
    self.assertLess(fCoverage(vSource, vTarget), 0.6)

  def test_coverage_ignores_latex_comments_of_the_draft(self) -> None:
    vSource = "Texto fiel de la pagina"
    vTarget = "% source-page: 1\nTexto fiel de la pagina\n% nota interna"
    self.assertEqual(fCoverage(vSource, vTarget), 1.0)

  def test_accepts_dollar_inside_inline_literal_commands(self) -> None:
    vResult, vOutput = self.mRunValidator(
      r"""\documentclass{book}
\usepackage{listings}
\begin{document}
% source-page: 1; method: embedded; confidence: n/a
\chapter{Capítulo uno}
Texto fiel de la página con \lstinline{$HOME} y \verb|$FF| y \lstinline[language=C]!$argv!.
\end{document}
""",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 0, vOutput)

  def test_masks_inline_literals_without_changing_the_length(self) -> None:
    vLine = r"Prosa \lstinline{$HOME} y \verb|50%| final."
    vMasked = fMaskInlineLiterals(vLine)
    self.assertEqual(len(vMasked), len(vLine))
    self.assertNotIn("$", vMasked)
    self.assertNotIn("%", vMasked)
    self.assertIn("Prosa", vMasked)
    self.assertIn("final.", vMasked)

  def test_masks_the_language_and_the_body_of_mintinline(self) -> None:
    vLine = r"Usar \mintinline{python}{a = $b} después."
    vMasked = fMaskInlineLiterals(vLine)
    self.assertEqual(len(vMasked), len(vLine))
    self.assertNotIn("$", vMasked)
    self.assertNotIn("python", vMasked)
    self.assertIn("después.", vMasked)

  def test_does_not_mask_a_longer_command_with_the_same_prefix(self) -> None:
    vLine = r"\verbatiminput{listado.txt} y \lstinlinefalso{x}"
    self.assertEqual(fMaskInlineLiterals(vLine), vLine)

  def test_rejects_unclosed_environment(self) -> None:
    vResult, vOutput = self.mRunValidator(
      r"""\documentclass{book}
\begin{document}
% source-page: 1
\chapter{Capítulo uno}
Texto fiel de la página.
\begin{quote}
\end{document}
""",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 1)
    self.assertIn("sigue abierto", vOutput)

  def test_detects_a_marker_written_without_the_metadata_part(self) -> None:
    vResult, vOutput = self.mRunValidator(
      r"""\documentclass{book}
\begin{document}
% source-page: 1
\chapter{Capítulo uno}
Texto fiel de la página.
\end{document}
""",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 0, vOutput)
    self.assertIn("Marcadores detectados: 1", vOutput)

  def test_rejects_markdown_heading_outside_literal_environment(self) -> None:
    vResult, vOutput = self.mRunValidator(
      r"""\documentclass{book}
\begin{document}
% source-page: 1
# Capítulo uno
Texto fiel de la página.
\end{document}
""",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 1)
    self.assertIn("encabezado Markdown", vOutput)

  def test_requires_source_page_marker_when_requested(self) -> None:
    vResult, vOutput = self.mRunValidator(
      r"""\documentclass{book}
\begin{document}
\chapter{Capítulo uno}
Texto fiel de la página.
\end{document}
""",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 1)
    self.assertIn("Faltan marcadores", vOutput)


if __name__ == "__main__":
  unittest.main()
