# Diagnóstico USB, QMI y DTR

## Alcance de la evidencia

Fuentes principales: F01, F02, F03, F06, F07, F22, F23 y las secciones 3–9 de F04.
Los identificadores y copias se resuelven en [índice](indice-y-evidencias.md).
Se trata de resultados históricos de una EM061K-GL Lenovo; inspeccionar el
equipo actual antes de afirmar qué está instalado o funciona.

| Elemento del caso | Valor documentado |
|---|---|
| Equipo | ThinkPad L14 Gen 6 AMD, tipo `21SE`, SKU `21SECTO1WW` |
| BIOS observadas | `R2VET20W (1.20)` (28/11/2025) y `R2VET31W (1.31)` (16/07/2026) |
| Sistema | Debian 13 trixie (`13.7` en F23) |
| Kernels de distintas sesiones | `6.12.100+deb13-amd64`, `6.12.101+deb13-amd64`, `6.12.107`, `<KERNEL_PERSONALIZADO_7.3>` |
| Herramientas documentadas | ModemManager `1.24.0`, libqmi `1.36.0`, libmbim `1.32.0`, fwupd `2.0.20` |
| Módem / firmware | EM061K-GL, `EM061KGLAAR01A02M2G_01.015` |
| Operador de firmware | `ROW_Generic_3GPP`, revisión `08010809` |

No convertir esos números en requisitos de versiones futuras. Si una decisión
depende de un comportamiento del kernel o de libqmi, comprobar su código o
documentación primaria de la versión presente.

## Identificar por capas

Empezar por `python3 scripts/diagnosticar.py` desde la carpeta de la skill,
o por `lsusb`, `lsusb -t`, `usb-devices`, `ip -brief link` y `mmcli -L` cuando
el usuario pida inspección de servicios. El helper sólo lee sysfs; los demás
comandos se ejecutan conscientemente según el alcance solicitado.

| Observación | Lo que acredita | Siguiente decisión |
|---|---|---|
| No aparece el dispositivo | Falta enumeración USB | Comprobar inventario, BIOS/presencia/alimentación antes del protocolo |
| Control `02/0e` + datos `0a`, driver `cdc_mbim` | Composición MBIM publicada y asociada | Consultar capacidades MBIM y seguir [activación](mbim-sim-fcc-datos.md) |
| MI_00 `RmNet` `ff/ff/ff`, bulk IN/OUT e interrupción | Candidato al transporte QMI observado | Verificar driver y DTR |
| WDM y net creados | Driver registró dispositivos | Una respuesta QMI es todavía necesaria |
| Modelo consultable por QMI | Canal de control responde | Consultar estado de radio y separar el objetivo MBIM |
| Radio on y registro | Fases de radio y red alcanzadas | Comprobar bearer, IP, rutas, DNS y datos |

Los nombres `3-4:1.0`, `/dev/cdc-wdm1`, `wwan0` y `Modem/0` son ejemplos de
sesiones. Localizar el padre USB de cada nodo con sysfs. Si se publican varias
EM061K o varios WDM de una unidad, exigir selección inequívoca.

### Descriptores del caso RmNet

```text
bNumInterfaces=2, pero interfaces numeradas 0 y 2 (bcdDevice=5.04)
MI_00 RmNet ff/ff/ff: bulk OUT 0x0f + bulk IN 0x8e + interrupt IN 0x81
MI_02 GPS   ff/ff/ff: interrupt IN 0x82
Modalias sin coincidencia en modules.alias:
  usb:v2C7Cp6008d0504dc00dsc00dp00icFFiscFFipFFin00
  usb:v2C7Cp6008d0504dc00dsc00dp00icFFiscFFipFFin02
```

Los avisos del kernel «invalid interface number: 2 but max is 1» y «has no
interface number 1» proceden del salto fijo `f0`→`f2` en
`/sbin/usb/compositions/Quectel` (ver
[reversing](reversing-y-limites-de-acceso.md)). No demuestran por sí solos
que el módem no arranque. Los alias `option` presentes en el kernel para
`2c7c:6008` exigen otras subclases/protocolos y no casan con `ff/ff/ff`; forzar
`option` produjo un tty aparente sin respuesta a `AT`/`ATI`. Las marcas udev de
ModemManager sobre Sahara/Firehose para `2c7c:6008` tampoco enlazan `qmi_wwan`
ni habilitan un canal EDL. Faltan endpoints de serie real en MI_02.

Pese a ello MI_02 permitió QMUX por endpoint de control:
`SEND_ENCAPSULATED_COMMAND` (`0x21/0x00`) y
`GET_ENCAPSULATED_RESPONSE` (`0xa1/0x01`). Respondió CTL con 28 servicios y DMS
con el mismo `low-power`. Esto no crea AT, NMEA ni MBIM. El transporte de F14
documenta que lecturas CDC de más de 4096 bytes devolvían `EINVAL`.

## Recuperar QMI con DTR

En los kernels documentados `6008` no figuraba en la tabla estática de
`qmi_wwan`. El alta genérica creaba WDM/net, pero QMI expiraba. Las entradas
Quectel pertinentes contienen información de controlador que aplica DTR.
El alta dinámica sin referencia no heredaba ese tratamiento en las pruebas.

Hay dos vías documentadas; no combinarlas sin comprender el estado inicial.

### Vía A: heredar la entrada Quectel 0121

Con acceso exclusivo, ruta de interfaz comprobada y tras retirar una posible
alta genérica previa, la escritura que funcionó fue:

```text
2c7c 6008 ff 2c7c 0121
```

Sus campos son vendor nuevo, product nuevo, clase de interfaz, vendor de
referencia y product de referencia. El kernel copia el `driver_info` de la
entrada `2c7c:0121`. Comprobar que esa entrada y su tratamiento son los
esperados en el kernel destino; no inferir el mismo resultado de una cadena
igual en una versión distinta.

La secuencia histórica está completa en F06 §6.5: detener consumidores,
desasociar la interfaz si procede, retirar el ID previo y añadir la entrada
con referencia. No retirar un ID compartido ni desasociar otras unidades a
ciegas. Esta vía se conserva como procedimiento documentado; el helper nuevo
utiliza explícitamente la vía B para controlar el orden.

### Vía B: enviar DTR manualmente

Secuencia de F02/F03:

1. Localizar la unidad y MI_00 RmNet; comprobar que aún son los seleccionados.
2. Cargar `qmi_wwan` y registrar `2c7c 6008 ff` si hace falta.
3. Desasociar MI_00 de `qmi_wwan`; usbfs necesita reclamar esa interfaz.
4. Reclamarla, enviar `SET_CONTROL_LINE_STATE`, liberarla.
5. Asociar de nuevo `qmi_wwan` y comprobar el driver y sus nodos.

Transferencia exacta documentada:

```text
bmRequestType=0x21  bRequest=0x22  wValue=3 (DTR|RTS)
wIndex=0           wLength=0
USBDEVFS_CLAIMINTERFACE -> USBDEVFS_CONTROL -> USBDEVFS_RELEASEINTERFACE
```

Los números de ioctl dependen de tamaño/ABI de las estructuras. La adaptación
calcula `USBDEVFS_CONTROL` con `ctypes.sizeof`, en lugar de asumir el valor
x86-64 `0xC0185500` que conserva el original.

El helper `scripts/rescatar_qmi.py` muestra por defecto un plan. `--aplicar`
requiere root y ModemManager/qmi-proxy detenidos. Se limita a una unidad y a
MI_00. Conserva el estado de alimentación si falla, intenta restaurar la
asociación anterior y no instala servicios ni modifica SIM/NVM. La exclusión
de consumidores se comprueba de nuevo al aplicar; el usuario/agente restaura
los servicios que haya detenido al terminar.

### Autosuspend, formato y verificación

F03 fija `power/control=on` para evitar perder DTR por suspensión. Tras éxito
del rescate manual ese cambio queda vigente mientras se necesite el canal;
se comunica el valor anterior para poder restituirlo. Reiniciar o reconectar
puede perder ID dinámico, asociación y DTR.

El alta DTR no establece por sí sola raw-IP. En F06 ModemManager lo negoció
después: `raw_ip=N` y aspecto Ethernet inicial pasaron a `Y` y flags
`POINTOPOINT,MULTICAST,NOARP`. No afirmar que una red `DOWN` ya tiene datos.
El intento de `qmi_wwan` sobre GPS podía fallar con `-22`; no era el fallo
principal si MI_00 respondía.

Con el WDM real seleccionado y consumidores coordinados, comprobar:

```text
qmicli -d NODO_WDM --device-open-qmi --dms-get-model
qmicli -d NODO_WDM --device-open-qmi --dms-get-operating-mode
```

En acceso compartido soportado usar `-p`/`--device-open-proxy`, sin mezclarlo
con una prueba que requiere exclusividad. En la prueba sobre adaptador externo
M.2 Key B → USB (`usb 3-2`, F22), `--device-open-qmi` devolvió
`CID allocation failed` mientras `--device-open-proxy` permitió interrogar con
éxito DMS (`--dms-get-model`, `--dms-get-revision`, `--dms-get-operating-mode`,
`--dms-get-ids`), UIM (`--uim-get-card-status`: `usim ready`, `PIN1 disabled`),
NAS (`--nas-get-serving-system`: `not-registered`, `Radio interfaces: 1`;
`--nas-get-signal-strength`: RSSI vacío) y WMS (6 rutas SMS en F20): recordar
que el proxy aporta visibilidad diagnóstica completa, pero no elude el error 47
ni escribe NVM. Modelo `EM061K-GL` recibido es evidencia útil. `Get Version Info`
expiró en unas sesiones MI_00 y funcionó en otras/MI_02; no es la única prueba
de salud.

## ModemManager y NetworkManager

En las sesiones iniciales ModemManager necesitó alrededor de 12 segundos;
un `No modems were found` a los 3–8 segundos era prematuro. Esperar el sondeo
con un límite y consultar el journal: QMI probe, plugin `quectel`, creación de
modem y puertos. No convertir una pausa fija de 12 segundos en garantía.

Autoconexión de perfiles GSM (`<PERFIL_GSM_1>`/`<PERFIL_GSM_2>`) desencadenó intentos de radio
y una cadena de diez timeouts que invalidaba el puerto. Esos nombres son
históricos. Si hay ese bucle, guardar los valores autoconnect de los perfiles
actuales, desactivarlos temporalmente, coordinar el servicio y consultar el
estado. Restaurar según el objetivo del usuario; no crear ni activar perfiles
ajenos. Un intento inicial de encendido puede ocurrir al iniciar el servicio.

## Persistencia opcional y retirada

El original F03 conserva `--status`, `--install` y `--uninstall`, así como
la lógica de una unidad oneshot y regla udev. No ejecutar su copia textual:
su estado elegía el último WDM y contiene una ruta de documentación antigua.
Las recetas completas siguen disponibles para adaptar una persistencia
solicitada expresamente.

| Variante histórica | Archivos |
|---|---|
| `em061k-qmi` | `/usr/local/sbin/em061k-qmi-setup`, `/etc/systemd/system/em061k-qmi.service`, `/etc/udev/rules.d/99-em061k-qmi.rules` |
| Variante anterior F01 | También `/usr/local/sbin/em061k-usb-dtr` |
| `lenovo-em061k-qmi-rescue` | Ejecutable, `.service` y `99-lenovo-em061k-qmi-rescue.rules` bajo las rutas equivalentes |

Oneshot terminado puede aparecer `inactive (dead)` con `0/SUCCESS`; no es un
demonio residente. Una automatización adaptada debe reconocer sólo la unidad
pertinente y salir si vuelve MBIM, documentar instalación/retirada y evitar
interferir con pruebas de primer protocolo.

Para deshacer un rescate temporal, considerar el driver previo, `new_id`, los
módulos cargados ex profeso para la prueba (`qmi_wwan`, `cdc_wdm`, `usbnet`,
`mii` en F23) y `power/control` guardados. El estado previo de la línea DTR no
es legible desde sysfs/usbfs: no enviar una transferencia de control USB extra
para imponer un valor de retorno supuesto (F23). Retirar un ID dinámico afecta
a las unidades que comparten ese ID; no hacerlo globalmente si otras lo
utilizan. La reversión de persistencia sólo elimina sus propios archivos
comprobados y restaura systemd/udev según corresponda.

## Resultado y límites

Informar por separado de USB, driver, nodos, respuesta QMI y radio. El helper
nuevo no envía una consulta QMI durante el rescate y por tanto sólo puede
afirmar «driver asociado y DTR enviado»; el protocolo permanece pendiente de
una comprobación explícita. La radio del caso siguió en `low-power` con error
47 al solicitar modos. Consultar el [historial](historial-y-vias-descartadas.md)
antes de reabrir esa prueba.
