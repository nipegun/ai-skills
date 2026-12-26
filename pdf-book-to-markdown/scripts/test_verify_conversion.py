#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Pruebas del verificador de conversiones Markdown."""

from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from verify_conversion import fCheckFences, fCoverage, fMain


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

  def mRunValidator(self, pMarkdown: str, *pArguments: str) -> tuple[int, str]:
    vPath = self.root / "libro.md"
    vPath.write_text(pMarkdown, encoding="utf-8")
    vStandardOutput = StringIO()
    vStandardError = StringIO()
    with redirect_stdout(vStandardOutput), redirect_stderr(vStandardError):
      vResult = fMain([str(self.workdir), str(vPath), *pArguments])
    return vResult, vStandardOutput.getvalue() + vStandardError.getvalue()

  def test_accepts_faithful_draft_with_its_page_marker(self) -> None:
    vResult, vOutput = self.mRunValidator(
      "<!-- source-page: 1; method: ocr; confidence: 97.50 -->\n\n"
      "# Capítulo uno\n\n"
      "Texto fiel de la página.\n\n"
      "```asm\n"
      "LOOP:   MOVE.B  (A0)+,D0\n"
      "```\n",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 0, vOutput)

  def test_accepts_a_labelled_fence_inside_an_open_block(self) -> None:
    # CommonMark: una cerca de cierre no admite etiqueta, así que la línea
    # «```python» es contenido del bloque y no lo cierra.
    vErrors, vBlocks, vTildes = fCheckFences(
      "```\nEjemplo de otro bloque:\n```python\nprint(1)\n```\n"
    )
    self.assertEqual(vErrors, [])
    self.assertEqual(vBlocks, 1)

  def test_detects_a_marker_written_without_the_metadata_part(self) -> None:
    vResult, vOutput = self.mRunValidator(
      "<!-- source-page: 1 -->\n\n"
      "# Capítulo uno\n\n"
      "Texto fiel de la página.\n",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 0, vOutput)
    self.assertIn("Marcadores detectados: 1", vOutput)

  def test_rejects_unclosed_fence(self) -> None:
    vResult, vOutput = self.mRunValidator(
      "<!-- source-page: 1 -->\n\n"
      "# Capítulo uno\n\n"
      "```\n"
      "Texto fiel de la página.\n",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 1)
    self.assertIn("sin cerrar", vOutput)

  def test_requires_source_page_marker_when_requested(self) -> None:
    vResult, vOutput = self.mRunValidator(
      "# Capítulo uno\n\nTexto fiel de la página.\n",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 1)
    self.assertIn("Faltan marcadores", vOutput)

  def test_rejects_a_document_without_markdown_extension(self) -> None:
    vPath = self.root / "libro.txt"
    vPath.write_text("# Capítulo uno\n", encoding="utf-8")
    vStandardOutput = StringIO()
    vStandardError = StringIO()
    with redirect_stdout(vStandardOutput), redirect_stderr(vStandardError):
      vResult = fMain([str(self.workdir), str(vPath)])
    self.assertEqual(vResult, 2)
    self.assertIn("extensión Markdown", vStandardError.getvalue())

  def test_coverage_counts_source_text_inside_an_html_comment(self) -> None:
    # En un libro sobre HTML el comentario es contenido del original: si se
    # descartara, esta omisión pasaría por cobertura completa.
    vSource = "<!-- Este comentario explica la estructura de la pagina -->"
    self.assertLess(fCoverage(vSource, "Otro texto distinto"), 0.2)

  def test_coverage_ignores_provenance_comments_of_the_draft(self) -> None:
    vSource = "Texto fiel de la pagina"
    vTarget = "<!-- source-page: 1 -->\n\nTexto fiel de la pagina\n"
    self.assertEqual(fCoverage(vSource, vTarget), 1.0)

  def test_warns_about_tilde_fences(self) -> None:
    vResult, vOutput = self.mRunValidator(
      "<!-- source-page: 1 -->\n\n"
      "# Capítulo uno\n\n"
      "Texto fiel de la página.\n\n"
      "~~~\n"
      "código\n"
      "~~~\n",
      "--require-page-markers",
    )
    self.assertEqual(vResult, 0, vOutput)
    self.assertIn("virgulillas", vOutput)


if __name__ == "__main__":
  unittest.main()
