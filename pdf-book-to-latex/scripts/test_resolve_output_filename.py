#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Pruebas del generador de nombres finales de pdf-book-to-latex."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from resolve_output_filename import (
  cExtension,
  cNameMaxBytes,
  cUnknownAuthor,
  cUnknownTitle,
  fResolveOutputFilename,
)


class ResolveOutputFilenameTests(unittest.TestCase):
  def setUp(self) -> None:
    self.temporary_directory = tempfile.TemporaryDirectory()
    self.root = Path(self.temporary_directory.name)

  def tearDown(self) -> None:
    self.temporary_directory.cleanup()

  def mMakePdf(self, pName: str) -> Path:
    vPdf = self.root / pName
    vPdf.touch()
    return vPdf

  def test_preserves_components_from_structured_source_name(self) -> None:
    vPdf = self.mMakePdf(
      "1978 - 6800 assembly languaje programming "
      "[Lance A. Leventhal].pdf"
    )
    vResult = fResolveOutputFilename(vPdf, self.root)
    self.assertEqual(
      vResult.filename,
      "1978 - 6800 assembly languaje programming "
      "[Lance A. Leventhal].tex",
    )
    self.assertIsNone(vResult.sequence)

  def test_uses_confirmed_metadata_for_unstructured_source(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    vResult = fResolveOutputFilename(
      vPdf,
      self.root,
      pYear="1984",
      pTitle="A Book",
      pAuthor="Ada Example",
    )
    self.assertEqual(vResult.filename, "1984 - A Book [Ada Example].tex")

  def test_uses_canonical_unknown_values(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    vResult = fResolveOutputFilename(vPdf, self.root)
    self.assertEqual(
      vResult.filename,
      f"0000 - {cUnknownTitle} [{cUnknownAuthor}].tex",
    )

  def test_allocates_sequential_unknown_names(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    (self.root / "0000 - Unknown title [Unknown author].tex").touch()
    (self.root / "0000 - Unknown title 001 [Unknown author].tex").touch()
    vResult = fResolveOutputFilename(vPdf, self.root)
    self.assertEqual(
      vResult.filename,
      "0000 - Unknown title 002 [Unknown author].tex",
    )
    self.assertEqual(vResult.sequence, 2)

  def test_continues_legacy_spelling_from_user_example(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    (self.root / "0000 - Unknown title [Unknown autor].tex").touch()
    vResult = fResolveOutputFilename(vPdf, self.root)
    self.assertEqual(
      vResult.filename,
      "0000 - Unknown title 001 [Unknown autor].tex",
    )

  def test_continues_legacy_title_spelling(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    (self.root / "0000 - Unkown title [Unknown author].tex").touch()
    vResult = fResolveOutputFilename(vPdf, self.root)
    self.assertEqual(
      vResult.filename,
      "0000 - Unkown title 001 [Unknown author].tex",
    )

  def test_allocates_sequence_for_known_book_without_overwriting(self) -> None:
    vPdf = self.mMakePdf("book.pdf")
    (self.root / "2001 - Title [Author].tex").touch()
    (self.root / "2001 - Title 001 [Author].tex").touch()
    vResult = fResolveOutputFilename(
      vPdf,
      self.root,
      pYear="2001",
      pTitle="Title",
      pAuthor="Author",
    )
    self.assertEqual(vResult.filename, "2001 - Title 002 [Author].tex")

  def test_continues_after_highest_sequence_without_reusing_gaps(self) -> None:
    vPdf = self.mMakePdf("book.pdf")
    (self.root / "2001 - Title [Author].tex").touch()
    (self.root / "2001 - Title 003 [Author].tex").touch()
    vResult = fResolveOutputFilename(
      vPdf,
      self.root,
      pYear="2001",
      pTitle="Title",
      pAuthor="Author",
    )
    self.assertEqual(vResult.filename, "2001 - Title 004 [Author].tex")

  def test_sanitizes_unsafe_filename_characters(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    vResult = fResolveOutputFilename(
      vPdf,
      self.root,
      pYear="20XX",
      pTitle='A/B: "Test"',
      pAuthor=r"Name\Alias[Editor]",
    )
    self.assertEqual(
      vResult.filename,
      "0000 - A-B- -Test- [Name-Alias-Editor-].tex",
    )

  def test_collapses_the_line_breaks_of_a_cover_title(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    vResult = fResolveOutputFilename(
      vPdf,
      self.root,
      pYear="1978",
      pTitle="Programación\navanzada\tde  sistemas",
      pAuthor="Ada\nExample",
    )
    self.assertEqual(
      vResult.filename,
      f"1978 - Programación avanzada de sistemas [Ada Example]{cExtension}",
    )

  def test_fits_a_very_long_title_in_the_filesystem_limit(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    vResult = fResolveOutputFilename(
      vPdf,
      self.root,
      pYear="1978",
      pTitle="Programación avanzada de sistemas operativos " * 8,
      pAuthor="Un Autor Con Varios Apellidos Compuestos",
    )
    self.assertLessEqual(len(vResult.filename.encode("utf-8")), cNameMaxBytes)
    self.assertTrue(vResult.filename.startswith("1978 - Programación avanzada"))
    self.assertTrue(
      vResult.filename.endswith(
        f"[Un Autor Con Varios Apellidos Compuestos]{cExtension}"
      )
    )
    (self.root / vResult.filename).touch()

  def test_fits_a_long_title_and_a_long_author_together(self) -> None:
    vPdf = self.mMakePdf("scan.pdf")
    vResult = fResolveOutputFilename(
      vPdf,
      self.root,
      pYear="1978",
      pTitle="Título larguísimo " * 12,
      pAuthor="Autor larguísimo " * 12,
    )
    self.assertLessEqual(len(vResult.filename.encode("utf-8")), cNameMaxBytes)
    (self.root / vResult.filename).touch()


if __name__ == "__main__":
  unittest.main()
