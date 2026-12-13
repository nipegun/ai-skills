#!/usr/bin/env python3
"""Inventario pasivo EM061K: sólo sysfs, sin QMI, servicios ni credenciales."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RUNTIME = ("2c7c", "6008")
EDL = ("05c6", "9008")


def leer(ruta: Path) -> str | None:
    try:
        return ruta.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return None


def numero(texto: str | None, base: int = 10) -> int | None:
    try:
        return int(texto, base) if texto is not None else None
    except ValueError:
        return None


def controlador(interfaz: Path) -> str | None:
    try:
        return (interfaz / "driver").resolve(strict=True).name
    except OSError:
        return None


def pertenece(ruta: Path, padre: Path) -> bool:
    real = ruta.resolve()
    return real == padre.resolve() or padre.resolve() in real.parents


def interfaces_usb(dispositivo: Path, bus: Path) -> list[dict]:
    candidatas = list(dispositivo.glob(f"{dispositivo.name}:*"))
    candidatas += list(bus.glob(f"{dispositivo.name}:*"))
    vistas: set[Path] = set()
    resultado = []
    for ruta in sorted(candidatas):
        real = ruta.resolve()
        if real in vistas or not pertenece(real, dispositivo):
            continue
        vistas.add(real)
        endpoints = []
        for ep in sorted(real.glob("ep_*")):
            direccion = numero(leer(ep / "bEndpointAddress"), 16)
            atributos = numero(leer(ep / "bmAttributes"), 16)
            endpoints.append({"direccion": direccion, "atributos": atributos})
        resultado.append({
            "nombre": real.name, "ruta": str(real),
            "numero": numero(leer(real / "bInterfaceNumber"), 16),
            "clase": leer(real / "bInterfaceClass"),
            "subclase": leer(real / "bInterfaceSubClass"),
            "protocolo": leer(real / "bInterfaceProtocol"),
            "etiqueta": leer(real / "interface"),
            "controlador": controlador(real), "endpoints": endpoints,
        })
    return resultado


def nodos_relacionados(sysfs: Path, clase: str, dispositivo: Path) -> list[str]:
    resultado = []
    for entrada in sorted((sysfs / "class" / clase).glob("*")):
        enlace = entrada / "device"
        if enlace.exists() and pertenece(enlace, dispositivo):
            if clase != "usbmisc" or entrada.name.startswith("cdc-wdm"):
                resultado.append(entrada.name)
    return resultado


def clasificar(interfaces: list[dict]) -> str:
    control = any(i["clase"] == "02" and i["subclase"] == "0e" for i in interfaces)
    datos = any(i["clase"] == "0a" for i in interfaces)
    if control:
        return "mbim_publicado" if datos else "mbim_descriptores_incompletos"
    if any(i["numero"] == 0 and i["clase"] == "ff" and i["etiqueta"] == "RmNet"
           for i in interfaces):
        return "rmnet_observado"
    return "sin_clasificar"


def inventariar(sysfs: Path = Path("/sys")) -> list[dict]:
    bus = sysfs / "bus/usb/devices"
    if not bus.is_dir():
        raise RuntimeError(f"No existe el árbol USB: {bus}")
    resultado = []
    for dispositivo in sorted(bus.glob("*")):
        vid = (leer(dispositivo / "idVendor") or "").lower()
        pid = (leer(dispositivo / "idProduct") or "").lower()
        if (vid, pid) not in {RUNTIME, EDL}:
            continue
        real = dispositivo.resolve()
        interfaces = interfaces_usb(real, bus)
        wdm = nodos_relacionados(sysfs, "usbmisc", real)
        red = nodos_relacionados(sysfs, "net", real)
        busnum = numero(leer(real / "busnum"))
        devnum = numero(leer(real / "devnum"))
        node = (f"/dev/bus/usb/{busnum:03d}/{devnum:03d}"
                if busnum is not None and devnum is not None else None)
        resultado.append({
            "usb": dispositivo.name, "ruta": str(real), "vid": vid, "pid": pid,
            "busnum": busnum, "devnum": devnum, "nodo_usb": node,
            "clasificacion": "edl_candidato_sin_identidad_confirmada" if (vid, pid) == EDL
                             else clasificar(interfaces),
            "interfaces": interfaces, "nodos_wdm": [f"/dev/{n}" for n in wdm],
            "interfaces_red": red, "power_control": leer(real / "power/control"),
            "capas": {
                "usb_enumerado": True,
                "driver_qmi": any(i["controlador"] == "qmi_wwan" for i in interfaces),
                "driver_mbim": any(i["controlador"] == "cdc_mbim" for i in interfaces),
                "nodo_wdm_presente": bool(wdm), "interfaz_red_presente": bool(red),
                "qmi_responde": None, "mbim_responde": None,
                "radio_online": None, "registro_movil": None, "trafico_datos": None,
            },
        })
    return resultado


def elegir(dispositivos: list[dict], nombre: str | None = None) -> dict:
    candidatos = [d for d in dispositivos if (d["vid"], d["pid"]) == RUNTIME]
    if nombre:
        candidatos = [d for d in candidatos if d["usb"] == nombre]
    if len(candidatos) != 1:
        raise RuntimeError("Seleccionar una EM061K 2c7c:6008 inequívoca con --dispositivo; "
                           f"candidatas coincidentes: {len(candidatos)}")
    return candidatos[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sysfs-root", type=Path, default=Path("/sys"),
                        help="árbol sysfs; permite verificar con fixtures offline")
    parser.add_argument("--dispositivo", help="nombre USB exacto para filtrar, por ejemplo 3-4")
    args = parser.parse_args()
    dispositivos = inventariar(args.sysfs_root)
    if args.dispositivo:
        dispositivos = [elegir(dispositivos, args.dispositivo)]
    print(json.dumps({"modo": "inspeccion_pasiva", "dispositivos": dispositivos,
                      "nota": "Los estados de protocolo/radio/red nulos no se han consultado. "
                              "05c6:9008 por sí solo no identifica una EM061K."},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
