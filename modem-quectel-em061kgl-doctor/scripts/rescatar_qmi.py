#!/usr/bin/env python3
"""Plan por defecto; --aplicar prepara sólo MI_00 con qmi_wwan y DTR manual."""
from __future__ import annotations

import argparse
import ctypes
import errno
import fcntl
import json
import os
import stat
import struct
import subprocess
import sys
import time
from pathlib import Path

from diagnosticar import RUNTIME, controlador, elegir, inventariar, leer, numero


class Control(ctypes.Structure):
    _fields_ = [("tipo", ctypes.c_uint8), ("peticion", ctypes.c_uint8),
                ("valor", ctypes.c_uint16), ("indice", ctypes.c_uint16),
                ("longitud", ctypes.c_uint16), ("timeout", ctypes.c_uint32),
                ("datos", ctypes.c_void_p)]


def ioc(direccion: int, numero: int, tamano: int) -> int:
    return (direccion << 30) | (tamano << 16) | (ord("U") << 8) | numero


def planificar(dispositivo: dict, total_runtime: int) -> dict:
    if total_runtime != 1:
        raise RuntimeError("El alta dinámica comparte VID:PID: el helper requiere una sola "
                           "EM061K conectada para no asociar otras unidades")
    if dispositivo["clasificacion"].startswith("mbim_"):
        return {"accion": "sin_cambios", "motivo": "La unidad publica MBIM", "usb": dispositivo["usb"]}
    interfaces = [i for i in dispositivo["interfaces"] if i["numero"] == 0]
    if len(interfaces) != 1:
        raise RuntimeError("No se encontró una única MI_00")
    interfaz = interfaces[0]
    if (interfaz["clase"], interfaz["subclase"], interfaz["protocolo"], interfaz["etiqueta"]) != (
            "ff", "ff", "ff", "RmNet"):
        raise RuntimeError("MI_00 no coincide con la composición RmNet validada")
    bulk = {e["direccion"] & 0x80 for e in interfaz["endpoints"]
            if e["direccion"] is not None and e["atributos"] is not None and e["atributos"] & 3 == 2}
    if bulk != {0, 0x80}:
        raise RuntimeError("Faltan endpoints bulk IN/OUT esperados")
    if interfaz["controlador"] not in {None, "qmi_wwan"}:
        raise RuntimeError("La interfaz tiene otro controlador; no se desasocia automáticamente")
    if dispositivo["power_control"] not in {"on", "auto"} or not dispositivo["nodo_usb"]:
        raise RuntimeError("Faltan estado de alimentación o identidad de nodo USB")
    return {"accion": "preparar_qmi_dtr", "usb": dispositivo["usb"],
            "dispositivo": dispositivo, "interfaz": interfaz,
            "operaciones": ["qmi_wwan", "power/control=on", "new_id genérico si falta",
                            "unbind MI_00", "DTR|RTS usbfs", "bind MI_00"],
            "persistencia": False, "consulta_qmi": False}


class Sistema:
    def __init__(self, plan: dict):
        self.plan = plan
        self.device = Path(plan["dispositivo"]["ruta"])
        self.interface = Path(plan["interfaz"]["ruta"])
        self.driver_dir = Path("/sys/bus/usb/drivers/qmi_wwan")

    def identidad(self) -> None:
        old = self.plan["dispositivo"]
        if (leer(self.device / "idVendor"), leer(self.device / "idProduct")) != RUNTIME:
            raise RuntimeError("La identidad USB seleccionada ha cambiado")
        if (numero(leer(self.device / "busnum")), numero(leer(self.device / "devnum"))) != (
                old["busnum"], old["devnum"]):
            raise RuntimeError("El dispositivo se ha reenumerado; reconstruir el plan")
        actuales = inventariar()
        if len([d for d in actuales if (d["vid"], d["pid"]) == RUNTIME]) != 1:
            raise RuntimeError("Ha cambiado el número de unidades EM061K")
        for campo, esperado in [("bInterfaceClass", "ff"), ("bInterfaceSubClass", "ff"),
                                ("bInterfaceProtocol", "ff"), ("interface", "RmNet")]:
            if leer(self.interface / campo) != esperado:
                raise RuntimeError("La composición de MI_00 ha cambiado")

    def exclusivo(self) -> None:
        if os.geteuid() != 0:
            raise RuntimeError("--aplicar requiere root")
        result = subprocess.run(["systemctl", "is-active", "ModemManager.service"],
                                capture_output=True, text=True, check=False)
        if result.stdout.strip() not in {"inactive", "failed", "unknown"} or result.returncode not in {3, 4}:
            raise RuntimeError("Detener ModemManager y comprobar su estado antes de aplicar")
        result = subprocess.run(["pgrep", "-x", "qmi-proxy"], capture_output=True, check=False)
        if result.returncode != 1:
            raise RuntimeError("qmi-proxy sigue activo o no pudo comprobarse")
        for node in self.plan["dispositivo"]["nodos_wdm"]:
            result = subprocess.run(["fuser", "--", node], capture_output=True, check=False)
            if result.returncode != 1:
                raise RuntimeError("El WDM sigue abierto o no pudo comprobarse")

    def cargar(self) -> None:
        subprocess.run(["modprobe", "qmi_wwan"], check=True, capture_output=True)

    def driver(self) -> str | None:
        return controlador(self.interface)

    def escribir(self, operacion: str, valor: str) -> None:
        ruta = self.device / "power/control" if operacion == "power" else self.driver_dir / operacion
        with ruta.open("w", encoding="ascii") as handle:
            handle.write(valor + "\n")

    def dtr(self) -> None:
        self.identidad()
        fd = os.open(self.plan["dispositivo"]["nodo_usb"], os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            self.identidad()
            if not stat.S_ISCHR(os.fstat(fd).st_mode):
                raise RuntimeError("El nodo USB no es un dispositivo de caracteres")
            argumento = bytearray(struct.pack("I", 0))
            fcntl.ioctl(fd, ioc(2, 15, ctypes.sizeof(ctypes.c_uint)), argumento, True)
            try:
                peticion = Control(0x21, 0x22, 3, 0, 0, 1000, None)
                fcntl.ioctl(fd, ioc(3, 0, ctypes.sizeof(Control)), peticion)
            finally:
                fcntl.ioctl(fd, ioc(2, 16, ctypes.sizeof(ctypes.c_uint)), argumento, True)
        finally:
            os.close(fd)

    def esperar_driver(self) -> None:
        limite = time.monotonic() + 3
        while time.monotonic() < limite:
            if self.driver() == "qmi_wwan":
                return
            time.sleep(0.05)
        raise RuntimeError("qmi_wwan no quedó asociado")


def aplicar(plan: dict, sistema: Sistema | None = None) -> dict:
    if plan["accion"] == "sin_cambios":
        return plan
    sistema = sistema or Sistema(plan)
    sistema.exclusivo()
    sistema.identidad()
    anterior = sistema.driver()
    if anterior not in {None, "qmi_wwan"} or anterior != plan["interfaz"]["controlador"]:
        raise RuntimeError("Cambió la asociación de driver; reconstruir el plan")
    power = plan["dispositivo"]["power_control"]
    interfaz = plan["interfaz"]["nombre"]
    agregado = False
    try:
        sistema.cargar()
        sistema.identidad()
        sistema.escribir("power", "on")
        try:
            sistema.escribir("new_id", "2c7c 6008 ff")
            agregado = True
        except OSError as exc:
            if exc.errno != errno.EEXIST:
                raise
        actual = sistema.driver()
        if actual not in {None, "qmi_wwan"}:
            raise RuntimeError("Otro controlador reclamó MI_00")
        if actual == "qmi_wwan":
            sistema.escribir("unbind", interfaz)
        sistema.dtr()
        sistema.identidad()
        sistema.escribir("bind", interfaz)
        sistema.esperar_driver()
    except BaseException as exc:
        errores = []
        try:
            sistema.identidad()
        except BaseException as changed:
            # No restaurar sobre una unidad que ha cambiado de identidad.
            exc.add_note(f"Restauración omitida por identidad no verificable: {changed}")
            raise exc from changed
        acciones = []
        if anterior is None and sistema.driver() == "qmi_wwan":
            acciones.append(("unbind", interfaz))
        elif anterior == "qmi_wwan" and sistema.driver() is None:
            acciones.append(("bind", interfaz))
        if agregado:
            acciones.append(("remove_id", "2c7c 6008"))
        acciones.append(("power", power))
        for operacion, valor in acciones:
            try:
                sistema.escribir(operacion, valor)
            except BaseException as rollback:
                errores.append(f"{operacion}: {rollback}")
        if errores:
            exc.add_note("Restauración incompleta: " + "; ".join(errores))
        raise
    return {"resultado": "driver_asociado_y_dtr_enviado", "usb": plan["usb"],
            "power_control_anterior": power, "power_control_actual": "on",
            "id_dinamico_agregado": agregado, "qmi_responde": None,
            "nota": "Verificar QMI y restaurar los servicios detenidos; no se cambió usbnet ni radio."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dispositivo", help="nombre USB exacto")
    parser.add_argument("--aplicar", action="store_true", help="ejecutar cambios volátiles")
    args = parser.parse_args()
    dispositivos = inventariar()
    dispositivo = elegir(dispositivos, args.dispositivo)
    plan = planificar(dispositivo, len([d for d in dispositivos if (d["vid"], d["pid"]) == RUNTIME]))
    print(json.dumps(aplicar(plan) if args.aplicar else {"modo": "plan_sin_cambios", **plan},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        for note in getattr(exc, "__notes__", []):
            print(note, file=sys.stderr)
        raise SystemExit(1)
