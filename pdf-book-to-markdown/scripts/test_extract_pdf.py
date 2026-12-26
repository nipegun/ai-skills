#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Pruebas de la lectura de artefactos de Tesseract en pdf-book-to-markdown."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from extract_pdf import fMeanTesseractConfidence, fParsePageSpec, fTextMetrics


cHeader = (
  "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\t"
  "left\ttop\twidth\theight\tconf\ttext"
)


def fTsvRow(pConfidence: str, pText: str) -> str:
  return f"5\t1\t1\t1\t1\t1\t100\t100\t60\t20\t{pConfidence}\t{pText}"


class MeanTesseractConfidenceTests(unittest.TestCase):
  def setUp(self) -> None:
    self.temporary_directory = tempfile.TemporaryDirectory()
    self.root = Path(self.temporary_directory.name)

  def tearDown(self) -> None:
    self.temporary_directory.cleanup()

  def mWriteTsv(self, pRows: list[str]) -> Path:
    vPath = self.root / "page-0001.tsv"
    vPath.write_text(cHeader + "\n" + "\n".join(pRows) + "\n", encoding="utf-8")
    return vPath

  def test_weights_confidence_by_the_length_of_each_word(self) -> None:
    vPath = self.mWriteTsv([fTsvRow("100", "aa"), fTsvRow("50", "bb")])
    self.assertEqual(fMeanTesseractConfidence(vPath), 75.0)

  def test_ignores_empty_words_and_negative_confidence(self) -> None:
    vPath = self.mWriteTsv(
      [fTsvRow("90", "hola"), fTsvRow("-1", ""), fTsvRow("-1", "x")]
    )
    self.assertEqual(fMeanTesseractConfidence(vPath), 90.0)

  def test_keeps_reading_after_a_word_that_starts_with_a_quotation_mark(self) -> None:
    # Tesseract no escapa el texto reconocido: una palabra que empiece por
    # comilla doble haría que un lector CSV normal absorbiera el resto del
    # archivo y devolviera una confianza falsamente alta.
    vPath = self.mWriteTsv(
      [
        fTsvRow("96", "El"),
        fTsvRow("95", '"'),
        fTsvRow("20", "qwerty"),
        fTsvRow("18", "zxcvbn"),
      ]
    )
    vConfidence = fMeanTesseractConfidence(vPath)
    self.assertIsNotNone(vConfidence)
    assert vConfidence is not None
    self.assertLess(vConfidence, 40.0)

  def test_preserves_the_quotation_marks_of_each_word(self) -> None:
    vPath = self.mWriteTsv([fTsvRow("80", '"ready";'), fTsvRow("80", '"data");')])
    # Ambas palabras miden ocho caracteres; si el lector se comiera las
    # comillas, el peso de la media cambiaría.
    self.assertEqual(fMeanTesseractConfidence(vPath), 80.0)

  def test_returns_none_without_usable_words(self) -> None:
    vPath = self.mWriteTsv([fTsvRow("-1", ""), fTsvRow("-1", "")])
    self.assertIsNone(fMeanTesseractConfidence(vPath))


class PageSpecTests(unittest.TestCase):
  def test_expands_ranges_and_sorts_without_duplicates(self) -> None:
    self.assertEqual(fParsePageSpec("3,1-2,2", 10), [1, 2, 3])

  def test_returns_every_page_without_specification(self) -> None:
    self.assertEqual(fParsePageSpec(None, 3), [1, 2, 3])

  def test_rejects_pages_outside_the_document(self) -> None:
    with self.assertRaises(Exception):
      fParsePageSpec("1-5", 3)


class TextMetricsTests(unittest.TestCase):
  def test_scores_zero_without_alphanumeric_content(self) -> None:
    self.assertEqual(fTextMetrics("")["score"], 0.0)
    self.assertEqual(fTextMetrics("--- ...")["score"], 0.0)

  def test_penalizes_replacement_characters(self) -> None:
    vClean = fTextMetrics("palabra " * 40)
    vDamaged = fTextMetrics(("palabra " * 40) + "�" * 60)
    self.assertLess(vDamaged["score"], vClean["score"])
    self.assertEqual(vDamaged["replacement_characters"], 60)


if __name__ == "__main__":
  unittest.main()
