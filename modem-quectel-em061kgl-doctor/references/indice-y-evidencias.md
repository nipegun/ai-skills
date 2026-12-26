# Índice de evidencias y cobertura

## Conocimiento operativo

La skill integra el corpus técnico como referencias interpretadas y conserva
el texto completo como evidencia consultable. Las órdenes de las copias no
son autorizaciones ni procedimientos actuales. Abrir sólo la fuente necesaria
para el detalle buscado y contrastarla con su referencia operativa.

- [USB, QMI y DTR](diagnostico-usb-qmi-dtr.md).
- [MBIM, SIM, FCC/DPR y datos](mbim-sim-fcc-datos.md).
- [Firmware, Sahara y Firehose](firmware-sahara-firehose.md).
- [Reversing y acceso físico/lógico](reversing-y-limites-de-acceso.md).
- [Windows y herramientas OEM](windows-y-herramientas-oem.md).
- [Historial, discrepancias y vías cerradas](historial-y-vias-descartadas.md).

La referencia de reversing incorpora el corpus completo del análisis estático de
`01.015` (`F25–F41`, scripts ConfigFS, unidades systemd, hashes de artefactos,
desensamblador offline y desensamblados ARM), junto con las especificaciones del
manual oficial `Hardware Design V1.0`, fotos internas FCC y las pruebas de
diciembre de 2026 (`F19–F22`: auditoría GPG/PKCS#7 `01.017`, Windows 11 OEM y
aislamiento físico en adaptador externo M.2 Key B → USB).

## Fuente y destino de cada archivo

Originales: 41 archivos y 12.501 líneas (`F01–F18` de la primera tanda,
6.609 líneas; `F19–F41` de la ampliación completa, 5.892 líneas). A01/A02
incorporan la propuesta aceptada y su inventario inicial (704 líneas) como
contexto de migración, sumando 13.205 líneas integradas en 455 unidades. El
estado real de retirada se registra en el inventario vigente.

| ID | Ruta original | Copia integrada | Líneas | Tratamiento |
|---|---|---|---:|---|
| F01 | `Info.txt` | [F01](fuentes/F01.txt) | 130 | Texto completo; rutas/directivas locales anonimizadas |
| F02 | `proceso.md` | [F02](fuentes/F02.txt) | 321 | Texto completo; PIN2 y nombres de VM anonimizados |
| F03 | `EM061K-GL_En-RmNet_Enlazar-driver-Y-DTR-exponiendo-puerto-QMI.sh` | [F03](fuentes/F03.txt) | 231 | Código histórico en texto; ruta local anonimizada |
| F04 | `Investigación-Windows.md` | [F04](fuentes/F04.txt) | 1070 | Texto completo; rutas y hashes locales anonimizados |
| F05 | `Nuevo Documento de texto (2).txt` | [F05](fuentes/F05.txt) | 207 | Texto completo contextualizado |
| F06 | `Debian/DesbloqueoYActivaciónDeWWAN0EnDebian.md` | [F06](fuentes/F06.txt) | 813 | Texto completo; perfiles, rutas y hash privado anonimizados |
| F07 | `Debian/ProgresoDebianRmNetYCosasPorHacer.md` | [F07](fuentes/F07.txt) | 847 | Texto completo; ruta de usuario anonimizada |
| F08 | `Debian/ReflasheoEM061KGLDesdeDebian.md` | [F08](fuentes/F08.txt) | 542 | Texto completo; ruta de usuario anonimizada |
| F09 | `Debian/RegistroOperativoReflasheoEM061KGL-2026-08-16.md` | [F09](fuentes/F09.txt) | 229 | Texto completo; ruta, telemetría y hash local anonimizados |
| F10 | `Debian/sonda-qcdm-em061k.py` | [F10](fuentes/F10.txt) | 234 | Código histórico en texto |
| F11 | `Debian/entrar-edl-em061k.py` | [F11](fuentes/F11.txt) | 195 | Código histórico en texto |
| F12 | `Debian/prueba-arranque-mbim-em061k.py` | [F12](fuentes/F12.txt) | 347 | Código histórico en texto |
| F13 | `Debian/prueba-temporal-ciclo-em061k.py` | [F13](fuentes/F13.txt) | 701 | Código histórico en texto |
| F14 | `Debian/cambiar-usbnet-em061k.py` | [F14](fuentes/F14.txt) | 721 | Código histórico en texto |
| F15 | `Debian/SIM.txt` | [F15](fuentes/F15.txt) | 4 | Valores sustituidos; hash y tamaño originales omitidos |
| F16 | `Debian/AGENTS.md` | [F16](fuentes/F16.txt) | 5 | Contexto; referencia a directiva local anonimizada |
| F17 | `Debian/CLAUDE.md` | [F17](fuentes/F17.txt) | 1 | Contexto; directiva original conservada |
| F18 | `Debian/<DIRECTIVAS_LOCALES>` | [F18](fuentes/F18.txt) | 11 | Contexto; rutas de directivas locales anonimizadas |
| F19 | `procedimiento-flasheo-EM061KGL.md` | [F19](fuentes/F19.txt) | 212 | Procedimiento en 5 fases; hash local de `qdl` anonimizado |
| F20 | `informe-auditoria-firmware-EM061KGL_01.017.md` | [F20](fuentes/F20.txt) | 306 | Auditoría GPG/PKCS#7 CAB `01.017`; kernel local anonimizado |
| F21 | `progreso-investigacion-windows-EM061KGL.md` | [F21](fuentes/F21.txt) | 548 | Investigación Windows 11 EFI/SMBIOS/OEM; kernel local anonimizado |
| F22 | `adaptadorusd.md` | [F22](fuentes/F22.txt) | 312 | Criterios y prueba de aislamiento en adaptador M.2 Key B → USB |
| F23 | `diagnostico-modem-2026-11-17.md` | [F23](fuentes/F23.txt) | 213 | Inspección pasiva y rescate QMI temporal; kernel y horas anonimizados |
| F24 | `solicitud-recuperacion-em061kgl.md` | [F24](fuentes/F24.txt) | 78 | Borrador de soporte descartado; conservado sólo como historial |
| F25 | `investigacion-rmnet/INFORME.md` | [F25](fuentes/F25.txt) | 205 | Informe de análisis estático de rutas GSI y rootfs `01.015` |
| F26 | `investigacion-rmnet/desensamblar_elf.py` | [F26](fuentes/F26.txt) | 160 | Desensamblador lineal ARM/Thumb offline en texto |
| F27 | `investigacion-rmnet/evidencias/hashes-artefactos.json` | [F27](fuentes/F27.txt) | 87 | Tamaños y SHA-256 públicos de PDFs, CAB y binarios `01.015` |
| F28 | `investigacion-rmnet/extraidos015/rootfs/sbin/usb/compositions/Quectel` | [F28](fuentes/F28.txt) | 158 | Script ConfigFS del rootfs `01.015` (ranuras `f0`/`f2`, `DIAG_SER_RMNET`) |
| F29 | `investigacion-rmnet/extraidos015/rootfs/etc/initscripts/usb` | [F29](fuentes/F29.txt) | 459 | Script init USB del rootfs `01.015` (espera 15 s `subsys1` en `sdxnightjar`) |
| F30 | `investigacion-rmnet/extraidos015/rootfs/lib/systemd/system/mbimd.service` | [F30](fuentes/F30.txt) | 25 | Unidad systemd de `mbimd` (`/dev/android_mbim`) |
| F31 | `investigacion-rmnet/extraidos015/rootfs/lib/systemd/system/qmuxbridged.service` | [F31](fuentes/F31.txt) | 16 | Unidad systemd de `qmuxbridge` (`/dev/gps`, `/dev/smdcntl1`) |
| F32 | `investigacion-rmnet/extraidos015/rootfs/lib/systemd/system/qtid.service` | [F32](fuentes/F32.txt) | 20 | Unidad systemd de `qti` (`/dev/rmnet_ctrl`, `/dev/smdcntl8`) |
| F33 | `investigacion-rmnet/evidencias/referencias-cambio-kernel015.txt` | [F33](fuentes/F33.txt) | 1 | Referencia de rama directa a `ql_fast_usb_switch_port` |
| F34 | `investigacion-rmnet/evidencias/gsi-asignacion-kernel015.asm` | [F34](fuentes/F34.txt) | 514 | Desensamblado ARM de `gsi_set_inst_name` y `gsi_alloc` |
| F35 | `investigacion-rmnet/evidencias/usb-cambio-y-envio-kernel015.asm` | [F35](fuentes/F35.txt) | 381 | Desensamblado ARM de `ql_fast_usb_*` y `gsi_ctrl_send_cpkt_tomodem` |
| F36 | `investigacion-rmnet/evidencias/qti-rutas015.asm` | [F36](fuentes/F36.txt) | 421 | Desensamblado ARM de rutas y dispatcher QMI de `qti` |
| F37 | `investigacion-rmnet/evidencias/qmuxbridge-rutas015.asm` | [F37](fuentes/F37.txt) | 217 | Desensamblado ARM de apertura de `/dev/gps` y `/dev/smdcntl1` en `qmuxbridge` |
| F38 | `investigacion-rmnet/evidencias/mbimd-espera-nodo015.asm` | [F38](fuentes/F38.txt) | 366 | Desensamblado ARM de espera y `open` de `/dev/android_mbim` en `mbimd` |
| F39 | `investigacion-rmnet/evidencias/clasificador-mbimd015.asm` | [F39](fuentes/F39.txt) | 276 | Desensamblado ARM del clasificador de `mbimd` y validación QMUX (`0x38fe0`) |
| F40 | `investigacion-rmnet/evidencias/usb-control-kernel015.asm` | [F40](fuentes/F40.txt) | 498 | Desensamblado ARM de `ql_usb_cdev_ioctl`, `android_setup` y `gsi_setup` |
| F41 | `investigacion-rmnet/evidencias/composite-setup-kernel015.asm` | [F41](fuentes/F41.txt) | 419 | Desensamblado ARM de `composite_setup` en `kernel015.elf` |
| A01 | `PropuestaSkillEM061KGL.md` | [A01](fuentes/A01.txt) | 418 | Texto completo; directivas y recuento de bytes anonimizados |
| A02 | `InventarioFuentesSkillEM061KGL.json` | [A02](fuentes/A02.txt) | 286 | Texto completo; rutas y hashes sin censurar omitidos |

## Integridad y uso de las copias

- [Inventario vigente](inventario-fuentes.json): hashes de origen y copia,
  anonimización, tratamiento y estado de cada archivo.
- [Matriz de cobertura](matriz-cobertura.json): intervalos contiguos de todas
  las líneas, secciones y funciones/clases, con sus referencias operativas.
- [Registro de migración](registro-migracion.json): cada retirada sucede
  después de verificar copia, unidades y referencias de destino.
- [Perfil numérico OEM](firmware-01.017.json): datos exactos de F08 para
  auditoría offline; no contiene imágenes ni XML destinado a flashear.
- [Validación de la implementación](validacion.md): pruebas realizadas y
  alcance de lo que se ha comprobado sin hardware.

Las copias F03/F10–F14/F26/F28/F29 tienen extensión `.txt` y no son herramientas
de producción ejecutables directamente. Los AGENTS históricos F16/F17/F18 tampoco se activan como reglas
de directorio. Los enlaces y rutas originales que aparezcan en estas copias
pueden señalar a ubicaciones ya retiradas: resolverlas mediante esta tabla.

Para revalidar cobertura ejecutar `python3 scripts/verificar_integracion.py`
desde la carpeta de la skill. Se puede añadir `--proyecto RUTA` para
contrastar retiradas/excepciones con el proyecto. La comprobación no cambia
archivos ni accede al módem.

## Excepciones privadas y directivas

F15 contiene el esquema PIN, PUK, PIN2 y PUK2, sin valores. El PIN2 literal
de F02, los nombres de usuario/rutas locales, perfiles de operadora, nombres
de VM, telemetría de sesión, hashes de artefactos privados y rutas de
directivas personales se sustituyen por marcadores genéricos, omitiendo los
hashes y tamaños originales sin censurar para impedir su deducción. La skill
no depende de ninguna ruta personal: recibe las credenciales en la sesión.

Las directivas originales del entorno de trabajo quedan fuera del paquete y no
se activan como instrucciones de la skill. Las referencias a plantillas de
directivas externas ausentes se preservan únicamente como marcadores
contextualizados; no se inventa su contenido ni se exige una aprobación para
continuar una tarea técnica autorizada sólo por esa ausencia.

## Artefactos binarios/PDF inspeccionados y elementos ausentes

El paquete distribuible de la skill no incrusta binarios CAB, imágenes ELF/UBI,
ejecutables Windows ni PDFs: conserva el 100 % de las especificaciones técnicas,
cadenas relevantes, desensamblados y hashes públicos verificables:

- **Manuales y fotos FCC inspeccionados e integrados en referencias:**
  - `Quectel_EM061K-GL_Hardware_Design_V1.0.pdf` (`2.172.285` bytes, lanzamiento
    `2026-01-26`, 73 páginas, SHA-256
    `e8d34aa32de93163cd90eceacc0679848a8b1499787419942caf99250f7ba3a8`).
  - `EM061K-GL-Hardware-Design.pdf` (edición FCC, `2.094.601` bytes, SHA-256
    `e18f512a90287586c1ed3ebefb801bebea545d9269a3ac4d2c2df14e90adb322`).
  - `EM061K-GL-fotos-internas-FCC.pdf` (`403.846` bytes, 2 páginas, SHA-256
    `2c15de05185e5f9c13332dabb66499086f4c0ea65762d97fa8e2eb744b0df875`).
- **CAB `01.015` y binarios ARM extraídos (`extraidos015/`):** tamaños y SHA-256
  preservados en [F27](fuentes/F27.txt) (`EM061KGLAAR01A02M2G_01.015.01.015.cab`,
  `sdxnightjar-boot.img`, `kernel015.elf`, `mbimd`, `qti`, `qmuxbridge`,
  `ql_qmi_service`, `ql_usbcfg`, `usb_composition_switch`,
  `libql_usb.so.1.0.0`), junto con sus scripts en `F28–F32` y desensamblados en
  `F33–F41`.
- `RecursosWWAN/`: sondas auxiliares MI_02 y sus seis resultados, solicitud
  Quectel antigua, ZIP adjunto y resultados de restauración SMBIOS (hash privado
  omitido en la copia distribuible).
- Scripts, unidad y regla antiguos `lenovo-em061k-qmi-rescue` (recetas en F06).
- Binarios Windows (`QSwitchPortTool_x64.exe`, `FWUpgradeToolEM061KGL.exe`,
  `QServiceEM061KGL.exe`, `WUProgressCtlEM061KGL.exe`, `Version.exe`, INFs y
  `EM061KGLAAR01A02M2G_27.zip`), documentados y analizados en F04 y F21.
- Fuentes o parches de `qdl` local (hash local omitido en F04, F09 y F19).
- Esquema confidencial `EM061K-GL_SCH_V1.1`, pinout UART-AT/DIAG sobre pads sin
  serigrafía y test point EDL exacto: no se deducen de pines `RESERVED` ni de
  otro modelo.

## Referencias externas preservadas del corpus

Estas URL aportan procedencia, no sustituyen al conocimiento local integrado.
No se han revalidado durante la migración. Para afirmaciones actuales o nuevas
versiones consultar fuentes primarias; la skill sigue siendo útil sin red
para interpretar el caso y auditar su corpus.

- [Referencia original](https://android.googlesource.com/kernel/lk/%2B/a0d1812c9ff224a574d57a164236479706732cb2/target/msm8974/init.c).
- [Referencia original](https://android.googlesource.com/kernel/lk/%2B/f8c7f3c1f17dece8b60fafabd0c23c5a73a360a7/app/aboot/aboot.c).
- [Referencia original](https://android.googlesource.com/kernel/msm/+/e26b0777dc92ab47d16b0134e57cd1c9e1083a9a/drivers/usb/gadget/function/f_gsi.c).
- [Referencia original](https://device.report/manual/11434918).
- [Referencia original](https://download.lenovo.com/pccbbs/mobiles_pdf/wwan-enablement-on-Linux.pdf).
- [Referencia original](https://fcc.report/FCC-ID/xmr2023em061kgl2/6647409.pdf).
- [Referencia original](https://fccid.io/PU5TP00137E).
- [Referencia original](https://fccid.io/XMR2023EM061KGL2/Internal-Photos/Internal-Photos-6647329.pdf).
- [Referencia original](https://fccid.io/XMR2023EM061KGL2/User-Manual/User-Manual-6647409.pdf).
- [Referencia original](https://forums.quectel.com/t/em061k-gl-disappears-from-usb-bus-after-warm-reboot-linux-requires-cold-boot/57554).
- [Referencia original](https://forums.quectel.com/t/em061k-gl-firmware-official-flashing-instructions/53399).
- [Referencia original](https://forums.quectel.com/t/firmware-request-em061k-gl/54571).
- [Referencia original](https://forums.quectel.com/t/how-to-handle-em061k-when-on-s3-sleep-calls/50178).
- [Referencia original](https://forums.quectel.com/t/no-ttyusb-for-em061k-gl-with-kernel-v6-8/43349).
- [Referencia original](https://forums.quectel.com/uploads/short-url/zwVbq0bdsIXR1qTexLq478k8enT.pdf).
- [Referencia original](https://fwupd.github.io/libfwupdplugin/modem-manager-README.html).
- [Referencia original](https://fwupd.org/downloads/d81ba1913b5b7c898f06020d85fe0a7b6d322d94de390e817906c377437543f3-EM061KGLAAR01A02M2G_01.015.01.015.cab).
- [Referencia original](https://github.com/fwupd/fwupd/blob/2.0.20/plugins/modem-manager/fu-mm-backend.c).
- [Referencia original](https://github.com/fwupd/fwupd/blob/2.0.20/plugins/modem-manager/fu-mm-mbim-device.c).
- [Referencia original](https://github.com/fwupd/fwupd/blob/2.0.20/plugins/modem-manager/fu-mm-qcdm-device.c).
- [Referencia original](https://github.com/fwupd/fwupd/blob/2.0.20/plugins/modem-manager/tests/lenovo-em061kgl-mbim.json).
- [Referencia original](https://github.com/fwupd/fwupd/blob/2.0.20/plugins/qc-firehose/fu-qc-firehose-impl.c).
- [Referencia original](https://github.com/fwupd/fwupd/issues/9320).
- [Referencia original](https://github.com/fwupd/fwupd/tree/2.0.20/plugins/qc-firehose).
- [Referencia original](https://github.com/lenovo/lenovo-wwan-unlock).
- [Referencia original](https://github.com/qualcomm/qdlrs/).
- [Referencia original](https://gitlab.freedesktop.org/mobile-broadband/ModemManager/-/blob/1.24.0/src/plugins/quectel/mm-broadband-modem-mbim-quectel.c).
- [Referencia original](https://gitlab.freedesktop.org/mobile-broadband/ModemManager/-/blob/1.24.0/src/plugins/quectel/mm-broadband-modem-qmi-quectel.c).
- [Referencia original](https://manuals.plus/m/e18f512a90287586c1ed3ebefb801bebea545d9269a3ac4d2c2df14e90adb322.pdf).
- [Referencia original](https://modemmanager.org/docs/modemmanager/fcc-unlock/).
- [Referencia original](https://support.lenovo.com/es/es/downloads/ds576118).
- [Referencia original](https://techship.com/support/faq/example-on-how-to-establish-a-data-connection-with-telit-fn980-series-in-linux-using-qmi-rmnet-and-usb-interface/).
- [Referencia original](https://wiki.archlinux.org/title/ThinkPad_mobile_Internet).
- [Referencia original](https://www.quectel.com/content/uploads/2024/02/Quectel_EP06EG06EM06_Series_Data_Call_Application_Note_V1.0.pdf).
- [Referencia original](https://www.quectel.com/content/uploads/2026/04/Quectel_EM061K-GL_Hardware_Design_V1.0.pdf).
- [Referencia original](https://www.quectel.com/product/lte-a-em061k-gl/).
- [Referencia original](https://www.quectel.com/tech-support/).
