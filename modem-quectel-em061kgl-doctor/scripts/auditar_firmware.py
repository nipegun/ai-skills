#!/usr/bin/env python3
"""Compara CAB/payload y plan Firehose con la auditoría histórica; no abre USB."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PERFIL = Path(__file__).resolve().parent.parent / "references/firmware-01.017.json"


def sha256(ruta: Path) -> str:
    digest = hashlib.sha256()
    with ruta.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def comprobar_archivo(ruta: Path, esperado: dict) -> dict:
    size = ruta.stat().st_size
    digest = sha256(ruta)
    if size != esperado["bytes"] or digest != esperado["sha256"]:
        raise ValueError(f"Tamaño o SHA-256 no coincide: {ruta.name}")
    return {"archivo": ruta.name, "bytes": size, "sha256": digest}


def entero(elemento: ET.Element, atributo: str) -> int:
    valor = elemento.attrib.get(atributo, "")
    if not valor.isascii() or not valor.isdecimal():
        raise ValueError(f"{elemento.tag}: {atributo} debe ser entero decimal explícito")
    return int(valor)


def analizar_plan(datos: bytes, perfil: dict) -> dict:
    if len(datos) > 1024 * 1024 or b"<!DOCTYPE" in datos.upper() or b"<!ENTITY" in datos.upper():
        raise ValueError("XML no admitido: tamaño o declaraciones de entidades")
    try:
        root = ET.fromstring(datos)
    except ET.ParseError as exc:
        raise ValueError(f"XML no válido: {exc}") from exc
    if root.tag != "data":
        raise ValueError("Se esperaba una raíz data")
    rawdata = []
    erases = []
    programs = []
    for op in root:
        if len(op):
            raise ValueError("No se admiten operaciones anidadas")
        if op.tag not in {"erase", "program"}:
            raise ValueError(f"Operación no perteneciente al plan auditado: {op.tag}")
        if op.tag == "erase" and "vendor" in op.attrib:
            if dict(op.attrib) != perfil["rawdata"]:
                raise ValueError("La orden propietaria Quectel perdió o cambió atributos")
            rawdata.append(dict(op.attrib))
            continue
        if (entero(op, "SECTOR_SIZE_IN_BYTES") != perfil["sector_bytes"] or
                entero(op, "physical_partition_number") != perfil["physical_partition"]):
            raise ValueError("Geometría o partición física no coincidente")
        start = entero(op, "start_sector")
        count = entero(op, "num_partition_sectors")
        if count <= 0 or start + count > perfil["planned_backup_sectors"]:
            raise ValueError("Intervalo fuera del rango documentado o vacío")
        item = {"start_sector": start, "num_partition_sectors": count}
        if op.tag == "program":
            name = op.attrib.get("filename", "")
            if name not in perfil["files"]:
                raise ValueError("Imagen no incluida en el inventario OEM")
            if op.attrib.get("file_sector_offset", "0") != "0":
                raise ValueError("Offset de archivo distinto de cero")
            if op.attrib.get("sparse", "false").lower() not in {"false", "0"}:
                raise ValueError("No se admite imagen sparse en este plan")
            if perfil["files"][name]["bytes"] != count * perfil["sector_bytes"]:
                raise ValueError("Tamaño de imagen y sectores declarados no coinciden")
            item = {"filename": name, **item}
            programs.append(item)
        else:
            erases.append(item)
    if rawdata != [perfil["rawdata"]] or not len(root) or dict(root[0].attrib) != perfil["rawdata"]:
        raise ValueError("Debe conservarse una única orden Quectel al principio")
    if erases != perfil["erases"] or programs != perfil["programs"]:
        raise ValueError("El orden o los intervalos difieren del plan OEM auditado")
    intervals = sorted((p["start_sector"], p["start_sector"] + p["num_partition_sectors"])
                       for p in programs)
    if any(left[1] > right[0] for left, right in zip(intervals, intervals[1:])):
        raise ValueError("Programaciones solapadas")
    for start, end in intervals:
        if not any(e["start_sector"] <= start and end <= e["start_sector"] + e["num_partition_sectors"]
                   for e in erases):
            raise ValueError("Programación fuera de los intervalos de borrado")
    erase_bytes = sum(e["num_partition_sectors"] for e in erases) * perfil["sector_bytes"]
    program_bytes = sum(p["num_partition_sectors"] for p in programs) * perfil["sector_bytes"]
    if (erase_bytes, program_bytes) != (perfil["normal_erase_bytes"], perfil["program_bytes"]):
        raise ValueError("Totales incoherentes con el perfil")
    return {"borrados_propietarios": len(rawdata), "borrados_normales": len(erases),
            "programaciones": len(programs), "bytes_borrados_normales": erase_bytes,
            "bytes_programados": program_bytes,
            "sbl1_programado_al_final": programs[-1]["filename"] == "sbl1.mbn",
            "rawdata_interpretado_como_nand_fisica": False}


def auditar_payload(ruta: Path, perfil: dict) -> dict:
    root = ruta.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("El payload debe ser un directorio extraído")
    archivos = []
    for name, expected in perfil["files"].items():
        path = (root / name).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Archivo fuera del directorio payload")
        archivos.append(comprobar_archivo(path, expected))
    xml = root / "firehose-rawprogram.xml"
    return {"archivos": archivos, "plan": analizar_plan(xml.read_bytes(), perfil)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cab", type=Path, help="CAB Lenovo _01.017 para comparar tamaño/hash")
    parser.add_argument("--payload", type=Path, help="directorio con los 14 archivos extraídos")
    args = parser.parse_args()
    if not args.cab and not args.payload:
        parser.error("Indicar --cab y/o --payload")
    perfil = json.loads(PERFIL.read_text())
    result = {"modo": "auditoria_offline", "firma_verificada": False,
              "dispositivo_abierto": False, "resultado_mbim_garantizado": False}
    if args.cab:
        result["cab"] = comprobar_archivo(args.cab, perfil["cab"])
    if args.payload:
        result["payload"] = auditar_payload(args.payload, perfil)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
