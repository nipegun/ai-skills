#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Pruebas del comprobador de requisitos de LaTeX."""

from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

import check_latex_requirements as checker
from check_latex_requirements import (
  cProbeListing,
  cTemplateListingMark,
  fBuildProbeDocument,
  fCompilationFailure,
  fDefaultTemplate,
  fInstallCommand,
  fInstallationProposal,
  fMain,
  fMissingFileFrom,
  fScopeOf,
)


# Todos los archivos que la comprobación busca con kpsewhich.
cEveryProbe = {vItem.probe: f"/texmf/{vItem.probe}" for vItem in checker.cRequirements}


def fProbesWithout(*pNames: str) -> dict[str, str | None]:
  dLocated: dict[str, str | None] = dict(cEveryProbe)
  for vItem in checker.cRequirements:
    if vItem.name in pNames:
      dLocated[vItem.probe] = None
  return dLocated


class ProbeDocumentTests(unittest.TestCase):
  def test_replaces_the_placeholder_with_accented_code(self) -> None:
    vDocument = fBuildProbeDocument(fDefaultTemplate())
    self.assertIn(cProbeListing, vDocument)
    self.assertNotIn(cTemplateListingMark, vDocument)
    self.assertIn(r"\begin{lstlisting}", vDocument)

  def test_falls_back_when_the_template_is_missing(self) -> None:
    vDocument = fBuildProbeDocument(Path("/no/existe/plantilla.tex"))
    self.assertIn(cProbeListing, vDocument)
    self.assertIn(r"\documentclass", vDocument)
    self.assertIn(r"\end{document}", vDocument)

  def test_the_real_template_exercises_the_literate_list(self) -> None:
    # La prueba de compilación solo detecta el fallo de «listings» con
    # UTF-8 si el listado lleva caracteres no ASCII.
    self.assertFalse(cProbeListing.isascii())


class ScopeTests(unittest.TestCase):
  def test_classifies_each_engine(self) -> None:
    self.assertEqual(fScopeOf("lualatex"), "unicode")
    self.assertEqual(fScopeOf("xelatex"), "unicode")
    self.assertEqual(fScopeOf("pdflatex"), "pdftex")


class CompilationFailureTests(unittest.TestCase):
  def test_extracts_the_first_engine_error(self) -> None:
    vOutput = "(cargando)\n./prueba.tex:12: LaTeX Error: File `x.sty' not found.\n"
    self.assertIn("File `x.sty' not found", fCompilationFailure(vOutput))

  def test_summarizes_an_output_without_a_recognizable_error(self) -> None:
    self.assertEqual(fCompilationFailure("primera\núltima\n"), "última")

  def test_describes_an_empty_output(self) -> None:
    self.assertIn("sin diagnóstico", fCompilationFailure("   \n"))


class MissingFileTests(unittest.TestCase):
  def test_extracts_the_style_file_a_engine_could_not_find(self) -> None:
    vDetail = "! LaTeX Error: File `polyglossia.sty' not found."
    self.assertEqual(fMissingFileFrom(vDetail), "polyglossia.sty")

  def test_extracts_a_file_reported_with_the_other_wording(self) -> None:
    vDetail = "! I can't find file `prueba.tex'."
    self.assertEqual(fMissingFileFrom(vDetail), "prueba.tex")

  def test_returns_none_for_an_unrelated_error(self) -> None:
    self.assertIsNone(fMissingFileFrom("! Undefined control sequence."))


class InstallationProposalTests(unittest.TestCase):
  def test_builds_apt_commands_without_repeating_packages(self) -> None:
    ldMissing = [
      {"name": "listings", "packages": checker.cLatexRecommended},
      {"name": "hyperref", "packages": checker.cLatexRecommended},
    ]
    with mock.patch.object(checker, "fDetectManager", return_value="apt"), \
        mock.patch.object(checker, "fAptPackageExists", return_value=True), \
        mock.patch.object(checker.shutil, "which", return_value=None):
      vProposal = fInstallationProposal(ldMissing, [])
    self.assertEqual(vProposal["packages"], ["texlive-latex-recommended"])
    self.assertEqual(
      vProposal["commands"],
      [
        "sudo apt-get update",
        "sudo apt-get install texlive-latex-recommended",
      ],
    )
    self.assertTrue(vProposal["requires_user_authorization"])
    self.assertFalse(vProposal["automatic_installation_performed"])

  def test_reports_a_package_that_apt_does_not_know(self) -> None:
    ldMissing = [{"name": "minted", "packages": checker.cLatexExtra}]
    with mock.patch.object(checker, "fDetectManager", return_value="apt"), \
        mock.patch.object(checker, "fAptPackageExists", return_value=False), \
        mock.patch.object(checker.shutil, "which", return_value=None):
      vProposal = fInstallationProposal(ldMissing, [])
    self.assertEqual(vProposal["packages"], [])
    self.assertEqual(vProposal["unavailable_packages"], ["texlive-latex-extra"])

  def test_adds_tlmgr_as_an_alternative_when_it_is_available(self) -> None:
    ldMissing = [{"name": "luaotfload", "packages": checker.cLuatex}]
    with mock.patch.object(checker, "fDetectManager", return_value="apt"), \
        mock.patch.object(checker, "fAptPackageExists", return_value=True), \
        mock.patch.object(
          checker.shutil, "which", side_effect=lambda name: "/usr/bin/tlmgr"
        ):
      vProposal = fInstallationProposal(ldMissing, [])
    self.assertEqual(vProposal["tlmgr_commands"], ["tlmgr install luaotfload"])

  def test_proposes_the_engine_package_when_no_engine_works(self) -> None:
    with mock.patch.object(checker, "fDetectManager", return_value="apt"), \
        mock.patch.object(checker, "fAptPackageExists", return_value=True), \
        mock.patch.object(checker.shutil, "which", return_value=None):
      vProposal = fInstallationProposal([], ["lualatex"])
    self.assertIn("texlive-luatex", vProposal["packages"])

  def test_returns_no_command_without_anything_to_install(self) -> None:
    self.assertEqual(fInstallCommand("apt", []), [])


class MainTests(unittest.TestCase):
  def setUp(self) -> None:
    self.temporary_directory = tempfile.TemporaryDirectory()
    self.root = Path(self.temporary_directory.name)

  def tearDown(self) -> None:
    self.temporary_directory.cleanup()

  def mRunChecker(
    self,
    *pArguments: str,
    pEngines: dict[str, bool],
    pLocated: dict[str, str | None],
    pUsable: dict[str, tuple[bool, str | None]] | None = None,
    pFonts: set[str] | None = None,
  ) -> tuple[int, str, dict[str, object]]:
    pUsable = pUsable or {}

    def fFakeWhich(pName: str) -> str | None:
      if pName in pEngines:
        return f"/usr/bin/{pName}" if pEngines[pName] else None
      return None

    def fFakeTest(pEngine: str, pDocument: str) -> tuple[bool, str | None]:
      return pUsable.get(pEngine, (True, None))

    vStandardOutput = StringIO()
    vStandardError = StringIO()
    with mock.patch.object(checker.shutil, "which", side_effect=fFakeWhich), \
        mock.patch.object(checker, "fLocateFiles", return_value=pLocated), \
        mock.patch.object(checker, "fTestEngine", side_effect=fFakeTest), \
        mock.patch.object(
          checker, "fInstalledFonts", return_value=pFonts
        ), \
        mock.patch.object(checker, "fDetectManager", return_value="apt"), \
        mock.patch.object(checker, "fAptPackageExists", return_value=True):
      with redirect_stdout(vStandardOutput), redirect_stderr(vStandardError):
        vCode = fMain(["--workdir", str(self.root), *pArguments])
    vReport = json.loads(
      (self.root / "latex-report.json").read_text(encoding="utf-8")
    )
    return vCode, vStandardOutput.getvalue() + vStandardError.getvalue(), vReport

  def test_reports_ready_with_every_requirement_installed(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "pdflatex",
      pEngines={"pdflatex": True},
      pLocated=dict(cEveryProbe),
    )
    self.assertEqual(vCode, 0, vOutput)
    self.assertEqual(vReport["status"], "ready")
    self.assertEqual(vReport["preferred_engine"], "pdflatex")
    self.assertEqual(vReport["missing_required"], [])
    self.assertFalse(vReport["automatic_installation_performed"])

  def test_blocks_when_a_required_package_of_the_chosen_engine_is_missing(
    self,
  ) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "pdflatex",
      pEngines={"pdflatex": True},
      pLocated=fProbesWithout("listings"),
    )
    self.assertEqual(vCode, 3)
    self.assertEqual(vReport["status"], "incomplete")
    self.assertEqual(
      [vItem["name"] for vItem in vReport["blocking_requirements"]], ["listings"]
    )
    self.assertIn("texlive-latex-recommended", vReport["installation_proposal"]["packages"])
    self.assertIn("impide compilar", vOutput)
    self.assertIn("no instalar nada por cuenta propia", vOutput)

  def test_keeps_working_when_only_another_branch_is_incomplete(self) -> None:
    # Reproduce el sistema real: pdfLaTeX compila, pero LuaLaTeX está roto
    # porque falta luaotfload. La conversión puede continuar.
    vCode, vOutput, vReport = self.mRunChecker(
      pEngines={"lualatex": True, "xelatex": False, "pdflatex": True},
      pLocated=fProbesWithout("luaotfload"),
      pUsable={"lualatex": (False, "Error in luaotfload")},
    )
    self.assertEqual(vCode, 0, vOutput)
    self.assertEqual(vReport["status"], "usable")
    self.assertEqual(vReport["preferred_engine"], "pdflatex")
    self.assertEqual(vReport["broken_engines"], ["lualatex"])
    self.assertEqual(vReport["blocking_requirements"], [])
    self.assertIn("otras vías", vOutput)
    self.assertIn("texlive-luatex", vReport["installation_proposal"]["packages"])

  def test_blocks_when_the_requested_unicode_engine_is_broken(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "lualatex",
      pEngines={"lualatex": True},
      pLocated=fProbesWithout("luaotfload"),
      pUsable={"lualatex": (False, "Error in luaotfload")},
    )
    self.assertEqual(vCode, 3)
    self.assertEqual(vReport["status"], "incomplete")
    self.assertEqual(vReport["usable_engines"], [])
    self.assertIn("impide compilar", vOutput)

  def test_blocks_without_any_engine_installed(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      pEngines={"lualatex": False, "xelatex": False, "pdflatex": False},
      pLocated=dict(cEveryProbe),
    )
    self.assertEqual(vCode, 3)
    self.assertIsNone(vReport["preferred_engine"])
    self.assertIn("no hay ninguna vía", vOutput)

  def test_ignores_a_missing_optional_package(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "pdflatex",
      pEngines={"pdflatex": True},
      pLocated=fProbesWithout("minted"),
    )
    # Un paquete opcional ausente se informa, pero no degrada el estado ni
    # entra en la propuesta de instalación.
    self.assertEqual(vCode, 0)
    self.assertEqual(vReport["status"], "ready")
    self.assertEqual([vItem["name"] for vItem in vReport["missing_optional"]], ["minted"])
    self.assertEqual(vReport["blocking_requirements"], [])
    self.assertEqual(vReport["installation_proposal"]["packages"], [])
    self.assertIn("Paquetes opcionales ausentes: minted", vOutput)

  def test_does_not_require_unicode_packages_for_pdflatex(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "pdflatex",
      pEngines={"pdflatex": True},
      pLocated=fProbesWithout("fontspec", "luaotfload", "polyglossia"),
    )
    self.assertEqual(vCode, 0)
    self.assertEqual(vReport["missing_required"], [])
    dApplies = {vItem["name"]: vItem["applies"] for vItem in vReport["requirements"]}
    self.assertFalse(dApplies["fontspec"])
    self.assertTrue(dApplies["listings"])

  def test_reports_the_fonts_the_unicode_template_declares(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "lualatex",
      pEngines={"lualatex": True},
      pLocated=dict(cEveryProbe),
      pFonts={"DejaVu Sans"},
    )
    self.assertEqual(vCode, 3)
    self.assertEqual(
      vReport["missing_fonts"], ["DejaVu Serif", "DejaVu Sans Mono"]
    )
    self.assertIn("fonts-dejavu", vReport["installation_proposal"]["packages"])
    self.assertIn("Fuentes de la plantilla ausentes", vOutput)

  def test_does_not_check_fonts_without_fontconfig(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "lualatex",
      pEngines={"lualatex": True},
      pLocated=dict(cEveryProbe),
      pFonts=None,
    )
    self.assertEqual(vCode, 0)
    self.assertFalse(vReport["font_check_performed"])
    self.assertEqual(vReport["missing_fonts"], [])

  def test_proposes_a_missing_file_that_is_not_in_the_fixed_list(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "pdflatex",
      pEngines={"pdflatex": True},
      pLocated=dict(cEveryProbe),
      pUsable={
        "pdflatex": (False, "! LaTeX Error: File `tikz.sty' not found.")
      },
    )
    self.assertEqual(vCode, 3)
    vProposal = vReport["installation_proposal"]
    self.assertEqual(vProposal["unlisted_missing_files"], ["tikz.sty"])
    self.assertTrue(vProposal["requires_user_authorization"])
    self.assertFalse(vProposal["automatic_installation_performed"])
    self.assertIn("tikz.sty", vOutput)

  def test_does_not_repeat_a_missing_file_already_in_the_fixed_list(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "lualatex",
      pEngines={"lualatex": True},
      pLocated=fProbesWithout("fontspec"),
      pUsable={
        "lualatex": (False, "! LaTeX Error: File `fontspec.sty' not found.")
      },
    )
    vProposal = vReport["installation_proposal"]
    self.assertNotIn("unlisted_missing_files", vProposal)
    self.assertIn("texlive-latex-recommended", vProposal["packages"])

  def test_skips_the_compilation_when_requested(self) -> None:
    vCode, vOutput, vReport = self.mRunChecker(
      "--engine", "pdflatex", "--skip-engine-test",
      pEngines={"pdflatex": True},
      pLocated=dict(cEveryProbe),
      pUsable={"pdflatex": (False, "no debería compilarse")},
    )
    self.assertEqual(vCode, 0, vOutput)
    self.assertFalse(vReport["engine_test_performed"])
    self.assertIsNone(vReport["engines"]["pdflatex"]["usable"])


if __name__ == "__main__":
  unittest.main()
