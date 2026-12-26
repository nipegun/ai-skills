#!/usr/bin/env python3
"""Verifica hashes, cobertura, enlaces y retiro registrado; sólo lee archivos."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

RAIZ = Path(__file__).resolve().parent.parent


def huella(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def dentro(raiz: Path, nombre: str) -> Path:
    ruta = (raiz / nombre).resolve()
    if not ruta.is_relative_to(raiz.resolve()):
        raise ValueError(f"Ruta fuera del paquete: {nombre}")
    return ruta


def verificar(raiz: Path, proyecto: Path | None = None) -> dict:
    refs = raiz / "references"
    inventory = json.loads((refs / "inventario-fuentes.json").read_text())
    matrix = json.loads((refs / "matriz-cobertura.json").read_text())
    records = inventory["fuentes"] + inventory.get("auxiliares", [])
    ids = {r["identificador"] for r in records}
    if len(records) != len(ids):
        raise ValueError("Identificadores de fuente duplicados")
    mapped = {r["identificador"]: r for r in matrix["archivos"]}
    if set(mapped) != ids or len(matrix["archivos"]) != len(ids):
        raise ValueError("La matriz no coincide con el inventario")
    count_units = 0
    count_lines = 0
    retired = 0
    retained = 0
    pending = 0
    for record in records:
        source_id = record["identificador"]
        data = dentro(raiz, record["copia_integrada"]).read_bytes()
        if huella(data) != record["sha256_integrado"]:
            raise ValueError(f"Copia alterada: {source_id}")
        if not record["anonimizado"] and huella(data) != record["sha256"]:
            raise ValueError(f"La copia íntegra no coincide con origen: {source_id}")
        lines = data.splitlines(keepends=True)
        if len(lines) != record["lineas_integradas"] or len(lines) != record["lineas"]:
            raise ValueError(f"Líneas incoherentes: {source_id}")
        cursor = 1
        for unit in mapped[source_id]["unidades"]:
            start, end = unit["inicio"], unit["fin"]
            if start != cursor or end < start or end > len(lines):
                raise ValueError(f"Hueco o solapamiento de cobertura: {source_id}")
            if huella(b"".join(lines[start - 1:end])) != unit["sha256_integrado"]:
                raise ValueError(f"Unidad integrada alterada: {source_id}:{start}")
            if not unit["referencias_operativas"]:
                raise ValueError(f"Unidad sin referencia operativa: {source_id}:{start}")
            for target in unit["referencias_operativas"]:
                if not dentro(raiz, target.split("#", 1)[0]).is_file():
                    raise ValueError(f"Referencia ausente: {target}")
            for symbol in unit.get("simbolos", []):
                if symbol["inicio"] < start or symbol["fin"] > end:
                    raise ValueError(f"Símbolo sin cobertura completa: {source_id}")
            cursor = end + 1
            count_units += 1
        if cursor != len(lines) + 1:
            raise ValueError(f"Final de archivo sin cubrir: {source_id}")
        count_lines += len(lines)
        status = record["estado_origen"]
        if status == "retirado_tras_verificacion":
            retired += 1
        elif status == "conservado_privado_o_directiva":
            retained += 1
        elif status == "pendiente_de_verificacion":
            pending += 1
        else:
            raise ValueError(f"Estado desconocido: {source_id}")
        if proyecto is not None:
            original = dentro(proyecto, record["ruta"])
            if status == "retirado_tras_verificacion":
                if original.exists() or original.is_symlink():
                    raise ValueError(f"El origen registrado como retirado sigue presente: {source_id}")
            elif not original.is_file() or (
                    record.get("sha256") and huella(original.read_bytes()) != record["sha256"]):
                raise ValueError(f"Origen conservado/pendiente alterado: {source_id}")
    if inventory["recuento"]["lineas"] != sum(r["lineas"] for r in inventory["fuentes"]):
        raise ValueError("Recuento original de líneas incoherente")
    if inventory["estado_migracion"] == "completa" and pending:
        raise ValueError("Migración completa con fuentes pendientes")
    links = 0
    for doc in raiz.rglob("*.md"):
        for match in re.finditer(r'\]\((<[^>]*>|[^)\n]*)\)', doc.read_text()):
            target = unquote(match.group(1).strip("<>"))
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            target = target.split("#", 1)[0]
            resolved = (doc.parent / target).resolve()
            if not resolved.is_relative_to(raiz.resolve()) or not resolved.is_file():
                raise ValueError(f"Enlace local roto: {doc.name}: {target}")
            links += 1
    for name in ("SKILL.md", "agents/openai.yaml"):
        if not (raiz / name).is_file():
            raise ValueError(f"Falta archivo obligatorio: {name}")
    # Detectar los formatos de credencial literal presentes en las fuentes iniciales.
    for path in raiz.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            text = path.read_text(encoding="utf-8")
            if re.search(r"--uim-verify-pin=PIN2,\d+", text) or re.search(
                    r"(?m)^\s*(?:PIN2?|PUK2?)\s*:\s*\d+\s*$", text):
                raise ValueError(f"Credencial literal en paquete: {path.name}")
    return {"archivos_originales": len(inventory["fuentes"]),
            "archivos_auxiliares": len(inventory.get("auxiliares", [])),
            "unidades_cubiertas": count_units, "lineas_integradas": count_lines,
            "origenes_retirados": retired, "origenes_conservados": retained,
            "origenes_pendientes": pending, "enlaces_locales_validos": links,
            "estado_migracion": inventory["estado_migracion"], "resultado": "correcto"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proyecto", type=Path,
                        help="comprueba además las retiradas y excepciones contra el proyecto original")
    args = parser.parse_args()
    print(json.dumps(verificar(RAIZ, args.proyecto), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
