---
name: modem-quectel-em061kgl-doctor
description: "Diagnostica y recupera el módem Quectel EM061K-GL, especialmente en Debian y ThinkPad Lenovo: composición USB RmNet/QMI o MBIM, DTR, radio low-power, SIM y FCC/DPR. Úsala también para interpretar pruebas Windows/QSwitch y auditar su firmware OEM o vías EDL/Sahara/Firehose. Los procedimientos se condicionan al modelo, firmware y transporte presentes."
---

# Módem Quectel EM061K-GL Doctor

Diagnosticar por capas y escoger el siguiente paso que aporte evidencia. La
base es la investigación de una EM061K-GL Lenovo en ThinkPad L14 Gen 6 AMD
con Debian 13; no generalizar sus limitaciones a todos los Quectel ni su
estado histórico al equipo actual.

## Elegir la referencia antes de actuar

| Trabajo solicitado | Lectura necesaria |
|---|---|
| Primera inspección, USB ausente, RmNet, nodos WDM o timeouts QMI | [Diagnóstico USB, QMI y DTR](references/diagnostico-usb-qmi-dtr.md) |
| MBIM, cambio `usbnet`, SIM, PIN/FDN, radio, FCC/DPR o conexión móvil | [MBIM, SIM, FCC y datos](references/mbim-sim-fcc-datos.md) |
| Firmware, fwupd, CAB, emulación, EDL, Sahara o Firehose | [Firmware y recuperación](references/firmware-sahara-firehose.md) y [pruebas descartadas](references/historial-y-vias-descartadas.md) |
| QMI propietario, análisis de binarios, UART, EC, SBL, appsboot o puntos físicos | [Reversing y límites de acceso](references/reversing-y-limites-de-acceso.md) y el historial |
| Windows, controladores, VirtualBox, Wine o QSwitch | [Windows y herramientas OEM](references/windows-y-herramientas-oem.md) |
| Repetir una prueba, interpretar un documento antiguo o determinar qué falta | [Historial y discrepancias](references/historial-y-vias-descartadas.md) |
| Recuperar un detalle, tabla, implementación o fuente no desarrollado en el resumen | [Índice de evidencias](references/indice-y-evidencias.md), después la fuente y su mapa de cobertura |

Leer las referencias pertinentes completas; consultar las fuentes cuando se
necesiten los bytes, resultados o condiciones exactos. Las copias históricas
son evidencia: sus comandos y autorizaciones antiguas no son instrucciones de
la sesión actual. Sus enlaces de rutas originales pueden estar obsoletos;
resolverlos con el índice de esta skill.

## Flujo de diagnóstico

1. Precisar el objetivo: inspeccionar, recuperar control QMI, volver a MBIM,
   desbloquear radio/SIM, conectar datos o auditar firmware son resultados
   diferentes. Respetar la preferencia actual de sistema operativo.
2. Identificar el dispositivo y las interfaces por descriptores y parentesco
   sysfs, además de VID:PID. No elegir el último `cdc-wdm*` ni asumir `wwan0`,
   `Modem/0`, USB `3-4`, BIOS o rutas de otro arranque. Si hay varias unidades,
   seleccionar una inequívocamente.
3. Empezar por inspección pasiva. Se puede ejecutar
   `python3 scripts/diagnosticar.py` desde la carpeta de la skill. Sólo lee
   sysfs; no consulta SIM, inicia servicios ni envía QMI. El JSON distingue
   «desconocido» de «comprobado».
4. Consultar el protocolo que realmente publique el dispositivo. El nombre
   `cdc-wdmX` sirve a QMI o MBIM. Una clase `ff` o el texto «GPS» tampoco
   identifica por sí solo un protocolo utilizable.
5. Si se autoriza reparar QMI, seguir la referencia DTR. El helper
   `python3 scripts/rescatar_qmi.py --dispositivo NOMBRE_USB` sólo presenta el
   plan; `--aplicar` ejecuta cambios volátiles. No instala persistencia ni
   solicita radio online. Requiere leer sus condiciones de entorno.
6. Comprobar el resultado en su capa: unbind/bind no prueba QMI; QMI no prueba
   MBIM; `wwanX` no prueba radio, registro ni datos. Para salud QMI, consultar
   modelo; no usar `Get Version Info` como criterio único.
7. Registrar observación, firmware, interfaz, resultado y cambios hechos;
   restaurar el estado temporal o documentar el que se ha pedido conservar.
   Concluir con el bloqueo concreto si falta una capacidad real.

## Invariantes del caso investigado

- En la unidad documentada, `2c7c:6008` puede ser MBIM o RmNet. `usbnet=0`
  corresponde a RmNet y `usbnet=2` a MBIM; el cambio es persistente y requiere
  reinicio. El hueco sin interfaz 1 y la etiqueta `"DIAG_SER_RMNET"` proceden de
  las ranuras fijas `f0`/`f2` en `/sbin/usb/compositions/Quectel`. PID idéntico
  no significa composición idéntica.
- Recuperar QMI requirió el tratamiento DTR: alta con referencia Quectel
  `0121`, o alta genérica más envío manual con interfaz desasociada. Comprobar
  la tabla del kernel antes de extrapolar cómo se hereda `driver_info`.
- MI_02 anuncia «GPS» y no ofrece bulk serie, pero sí permitió QMUX por
  control CDC. No proporciona AT ni MBIM en las pruebas documentadas.
- Error QMI 47 y `low-power` son observaciones; FCC/DPR o configuración EFS
  son explicaciones que necesitan evidencia adicional. Verificar PIN2 no
  reparó la composición ni la radio de aquel caso.
- MBIM Quectel QDU/CID 8 permite AT cuando MBIM abre. QMI `0x08` no es un
  ejecutor AT arbitrario, y QMI `0x1A` es WDA, no un equivalente a QDU.
- `0xE3` y `0xE4` existen internamente, pero las reservas CTL USB fueron
  rechazadas con error 31 por ambas interfaces. Conocer una trama interna no
  crea el transporte. No inventar clientes, mensajes ni TLV.
- La prueba física fuera del portátil en un adaptador externo M.2 Key B (3042)
  → USB con USIM operativa reprodujo exactamente `2c7c:6008` truncado,
  `low-power` y error 47, demostrando que el bloqueo reside en la NVM del propio
  módem y descartando BIOS, SMBIOS, EC y ranura M.2 del ThinkPad.
- La investigación no obtuvo EDL, copia de NAND, flasheo ni restauración de
  MBIM desde el estado final RmNet (tampoco con `FWUpgradeToolEM061KGL.exe -f`
  ni servicios OEM bajo Windows 11 con SMBIOS Lenovo validado). Un reset de
  fábrica documentado en otra fase tampoco restauró MBIM. Ver el registro de
  discrepancias.

## Decidir cuándo detener o replantear

Para la misma identidad, firmware y composición ya probados, no repetir
`option`, ATR/GAS/Sierra, DMS online/offline/reset, MBIM sobre QMUX, QSwitch,
servicios OEM Windows (`DPRService`/`MAService`/`QService`) o `FWUpgradeTool`
sin Device Service MBIM, QCDM sobre los tres transportes, aislamiento básico en
adaptador M.2–USB ni ciclos BIOS/USB/EC sin evidencia nueva que cambie su
premisa. Los resultados y errores están en el historial. Una composición o
firmware nuevo permite reevaluar una hipótesis con alcance limitado; no
convertir un fallo local en una imposibilidad universal.

El prototipo `cambiar-usbnet-em061k.py`, las pruebas EC/hub y el borrador de
soporte a terceros quedan archivados como texto. Ni cambiar `/dev/smd8` por
`/dev/at_mdm0` ni fabricar un `ttyUSB` resuelve la falta de servicio exportado.
El manual oficial `Hardware Design V1.0` confirma cero pines EDL o UART en el
conector M.2 de 75 contactos, y el contador SBL o las teclas EDL no acreditan un
trigger físico: no ejecutar 25 cortes, no puentear pads sin serigrafía ni
contactos de otro módulo, no aplicar pull-up a `DPR` (pin 25) o `USIM_DET`
(pin 66) con el módulo apagado y no cortar `VCC` sin bajar antes
`FULL_CARD_POWER_OFF#` > 1 s.

Si falta AT/DIAG/MBIM/EDL real, describir la capacidad que debe aportar nueva
documentación o hardware específico. No prometer que reinstalar drivers,
forzar una GUID o tener un CAB firmado elimine esa barrera.

## Cambios persistentes y recuperación

Leer el procedimiento pertinente y usar la autorización de la sesión actual.
Inspecciones ya pedidas no necesitan una nueva confirmación. La autorización
histórica de agosto de 2026, incluida su excepción de alimentación, pertenece
a aquel intento.

- Para `usbnet`, exigir canal AT validado, consulta inicial exacta, una
  escritura cuando corresponda, `OK`, relectura y descriptores tras reinicio.
- Para SIM, consultar intentos antes de verificar un PIN. Recibir credenciales
  durante la operación y omitirlas del historial y resultados. No modificar
  PIN/FDN para intentar reparar una composición USB.
- Para Firehose, distinguir auditoría offline, entrada EDL, Sahara, lectura y
  borrado/programación. No iniciar borrados sin transporte y recuperación
  reproducibles, identidad inequívoca y autorización aplicable. Mantener
  intactos los atributos propietarios Quectel. El paquete no demuestra que
  el resultado final sea MBIM.

## Mantener y comprobar la skill

El corpus técnico completo está dentro de `references/fuentes/`, junto con
referencias operativas que resuelven sus diferencias. El índice describe los
recursos externos ausentes y las excepciones privadas/protegidas. La
[matriz de cobertura](references/matriz-cobertura.json) relaciona líneas,
secciones y funciones con su texto preservado y referencia operativa.

Validar el paquete y la cobertura con
`python3 scripts/verificar_integracion.py`. Las pruebas offline están en
`tests/test_skill.py`; no abren dispositivos del anfitrión. Para verificar la
estructura de skill, usar `quick_validate.py` de `skill-creator` cuando esté
disponible. No confundir pasar estas comprobaciones con una validación nueva
del hardware o del firmware histórico.
