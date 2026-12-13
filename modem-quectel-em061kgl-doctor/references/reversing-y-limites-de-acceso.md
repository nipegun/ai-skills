# Reversing y límites de acceso

## Evidencia y versiones

Fuentes F04 §§14–19, F05, F07 §§5.7–5.18, F10–F14, F22 y F25–F41. Consultar
[índice](indice-y-evidencias.md) para las copias completas preservadas (incluidos
los scripts del rootfs `01.015`, unidades systemd, desensamblados ARM y el
desensamblador offline `F26`) y su procedencia. Son hallazgos de análisis
estático documentados: los binarios CAB/ELF/PDF no se copian en el paquete de la
skill; sus hashes públicos constan en `F27` y en esta referencia.

Se extrajo temporalmente `sdxnightjar-sysfs.ubi` del CAB `_01.017` y luego de
la versión exacta instalada `_01.015`. Entre las herramientas descritas están
cabextract/unzip, ubi_reader en entorno temporal, desensamblado ARM y análisis
de ELF/DTB. No ejecutar imágenes ARM del firmware en el anfitrión.

| Objeto | `_01.015` | `_01.017` |
|---|---|---|
| `mbimd` SHA-256 | `4b6ca370e1d3a7cfd51686b99acf961f38acf7d77583f57b2828d08d1b45be70` | `787b468eb4fde277fbeb8167410b4dc0cd6a4a0619c0932fe8e622a38c13a51e` |
| `ql_qmi_service` SHA-256 | `76dffd861b325bdb6ff84023a0693a95fa3e11964762230e0ea5fba775da74af` | Idéntico |
| Rutina SBL de contador | Idéntica byte a byte según el análisis | Idéntica |

No dar por idénticos todos los binarios porque comparten versión de familia.

## `mbimd` y selección de transporte

El análisis reconstruyó un clasificador que parte de transporte sin
clasificar y distingue QMUX de MBIM, y la ruta QDU/CID 8 a `/dev/at_mdm0`.
Se investigó la hipótesis de que Linux enviase QMI primero y cerrase una
oportunidad MBIM. Los ensayos limpios sin ModemManager/qmi-proxy ni driver
respondieron con EPIPE al primer MBIM_OPEN por MI_02, y después por MI_00
tras corte selectivo. El mecanismo interno exacto que selecciona QMUX no se
demostró completamente, pero la carrera con esos clientes quedó descartada
en las condiciones ensayadas.

La primera unidad de prueba tenía una ruta sysfs errónea y falló antes de
abrir USB; la ejecución corregida seguía siendo el primer protocolo de aquel
arranque. No confundir un fallo de preparación con respuesta del módem.

F12 contiene una sonda de consulta, resultado en `/run` y comprobaciones del
journal desde la última enumeración, ModemManager, qmi-proxy e interfaces sin
driver. Su `main` usa MI_02. F13 preserva la prueba por MI_00, el uso temporal
de ACL SPICE y la restauración. Las pruebas ya fallaron; los fuentes no se
promueven a herramientas operativas por conservar una estructura MBIM válida.

### Rutas GSI, scripts ConfigFS y desensamblados de `01.015` (F25–F41)

Se descargó el CAB público exacto `01.015` de LVFS (`83.140.362` bytes, SHA-256
`d81ba1913b5b7c898f06020d85fe0a7b6d322d94de390e817906c377437543f3`) y se
analizaron estáticamente su rootfs (`sdxnightjar-sysfs.ubi`) y el kernel ARM
`5.4.219-perf` (compilado el `2025-03-19`) extraído de `sdxnightjar-boot.img`
(`8.341.504` bytes, SHA-256
`d7763f5a6dfdc9bf9f0a6cee2e77f89d1eb1dc45dedc882b1ae8257c20307c9c`), del que
`vmlinux-to-elf 1.4.0` recuperó **88.055 símbolos** (`kernel015.elf`,
`22.119.204` bytes, SHA-256
`6eede4f0521706264884bf9d0f99b471485464f40065ae972de5efab01e48854`, base
heurística `0xc0008000`). No se ejecutó código ARM ni se envió ninguna orden al
módem.

#### Causa exacta de `DIAG_SER_RMNET` y del hueco en la interfaz 1 (F28, F29)

1. **`/etc/initscripts/usb` ([F29](fuentes/F29.txt)):** al iniciar monta
   ConfigFS en `/sys/kernel/config/usb_gadget/g1`, crea de antemano todos los
   directorios de función (`gsi.rmnet`, `gsi.mbim`, `gsi.gps`, `gsi.ecm`,
   `gsi.rndis`, `gsi.dpl`, `cser.dun.0`, `cser.dun.2`, `gser.0..3`, `ffs.diag`,
   `qdss.qdss`, etc.) y en la plataforma `sdxnightjar` (salvo arranque en
   `recoveryfs`) **retrasa la enumeración USB hasta 15 s** esperando a que
   `/sys/devices/platform/4080000.qcom,mss/subsys1/state` pase a `ONLINE`.
2. **`/sbin/usb/compositions/Quectel` ([F28](fuentes/F28.txt)), `ql_usbcfg` y
   `libql_usb.so.1.0.0`:** parte de valores base `0x2C7C:0x030b` (`"4G Module"`,
   `ffs.diag,qdss.qdss,gser.0,cser.dun.0,gsi.mbim,gsi.gps,gsi.dpl`) e invoca
   `ql_usbcfg -d -l` (`5.556` bytes, SHA-256 `307d8f93...`), que mediante
   `libql_usb.so.1.0.0` (`9.456` bytes, SHA-256 `3256fd3b...`) llama a
   `ql_rawdata_read_item` y escribe `/data/usb/quec_usb_{vid,pid,manufeature,product,func}`
   (además de controlar `/data/mbimd/qbi_enable_logging` y
   `/data/.qxdm_enable` con `-l/-L [qbi|qxdm]`).
3. **Cadena fija y ranuras fijas `f0..f7`:** la línea 63 de `F28` escribe
   incondicionalmente `"DIAG_SER_RMNET"` en
   `configs/c.1/strings/0x409/configuration` cualquiera que sea la composición,
   y el bucle `case` enlaza cada función con un índice fijo:
   - `gsi.{mbim,ecm,rndis,rmnet}` → `configs/c.1/f0`
   - `gsi.gps` → `configs/c.1/f2`
   - `ffs.diag` → `f3`, `gser.0` → `f4`, `cser.dun.0`/`cser.dun.2` → `f5`,
     `qdss.qdss` → `f6`, `gsi.dpl` → `f7` (coherente con `MI_03/04/05` de
     `qcser.inf` en Windows).
   Como `gsi.mbim` ocupa **dos** interfaces USB (`0` control y `1` datos) pero
   `gsi.rmnet` ocupa **una** sola (`0`), al pasar `quec_usb_func` de
   `gsi.mbim,gsi.gps` a `gsi.rmnet,gsi.gps` quedan enlazados `f0` (`MI_00`) y
   `f2` (`MI_02`) con el hueco sin interfaz `1` (el script sólo incluye un
   parche de relleno para el PID de ACER `0x012E`).

#### Separación de rutas GSI, unidades systemd y clasificador `mbimd`

En el kernel ([F34](fuentes/F34.txt)), `gsi_set_inst_name` (`0xc068c488`) asigna
`rmnet=2` → literal `rmnet_ctrl` (`0xc0ec025a`), `mbim=3` → `android_mbim`
(`0xc0ec0265`) y `gps=6` → `gps` (`0xc0ebb3e5`), mientras `gsi_alloc`
(`0xc068c344`) instala `gsi_setup` por instancia. Las unidades systemd
([F30](fuentes/F30.txt)–[F32](fuentes/F32.txt)) y desensamblados
([F36](fuentes/F36.txt)–[F39](fuentes/F39.txt)) acreditan tres consumidores
distintos dentro del Linux del módem:

| Función | Nodo interno | Unidad / binario consumidor | Detalle comprobado |
|---|---|---|---|
| `gsi.rmnet` (`MI_00`) | `/dev/rmnet_ctrl` | `qtid.service` → `/usr/bin/qti` (`38e8461f...`) | Prepara `/dev/smdcntl8` y `/dev/rmnet_ctrl` (`0x5458–0x54a0` en [F36](fuentes/F36.txt)); dispatcher QMI (`0x191b0`) trata WDS (`0x01`), DMS/CTL (`0x04`/`0x2b`), WDA (`0x1a`) y QOS/DFS (`0x30`); no traduce MBIM ni exporta `0xE4` |
| `gsi.gps` (`MI_02`) | `/dev/gps` | `qmuxbridged.service` → `/usr/bin/qmuxbridge` (`5174dc9f...`) | Abre `/dev/gps` (`0x2af0`) y `/dev/smdcntl1` (`0x2e04` en [F37](fuentes/F37.txt)) con 10 reintentos de `500.000 µs` |
| `gsi.mbim` (no enlazada) | `/dev/android_mbim` | `mbimd.service` → `/usr/bin/mbimd` (`4b6ca370...`) | `access` en `0x4f004` y espera/apertura `open` en `0x4f05c` ([F38](fuentes/F38.txt)); prepara también `mhi_pipe_12`, `mhi_ctrl`, `smdcntl0` e `ipa` |

El clasificador de `mbimd` en `0x4e264` ([F39](fuentes/F39.txt)) invoca la
validación QMUX de `0x38fe0`, que exige longitud `> 11` bytes, primer byte
`0x01`, longitud QMUX de 16 bits igual a `total - 1` y campos CTL coherentes: un
`MBIM_OPEN` (cuyo primer byte también es `0x01`) **no** se confunde con QMUX; si
falló en `MI_00`/`MI_02` fue porque esas funciones entregan sus colas a `qti` y
`qmuxbridge`, no a `/dev/android_mbim`.

#### Control USB del kernel y conmutación rápida local (F33, F35, F40, F41)

- `ql_usb_cdev_ioctl` (`0xc066d01c` en [F40](fuentes/F40.txt)) acepta únicamente
  `0x7501` (`ql_usbcfg --atonly`, que en usuarios invoca también
  `/sbin/usb/compositions/Quectel n 0.2 n cser.dun.0`) y `0x7502`
  (`ql_usbcfg --reset`), llamando a `ql_fast_usb_switch_port` (`0xc066c9dc`) y
  `ql_fast_usb_work_func` (`0xc066d058` en [F35](fuentes/F35.txt)). Son ioctls
  **locales** sobre `/dev/ql_usb` (única rama directa hallada en
  [F33](fuentes/F33.txt); no excluye referencias indirectas `MOVW`/`MOVT`), no
  solicitudes USB enviables desde el anfitrión.
- `android_setup` (`0xc066e6d8`) delega en `composite_setup` (`0xc06698c8` en
  [F41](fuentes/F41.txt)), que selecciona la interfaz destino y llama a
  `gsi_setup` (`0xc0692520` en [F40](fuentes/F40.txt)). `SEND_ENCAPSULATED_COMMAND`
  (`0x2100`) pasa a `gsi_ctrl_cmd_complete` (`0xc0693b40`) →
  `gsi_ctrl_send_cpkt_tomodem` (`0xc069369c` en [F35](fuentes/F35.txt)) hacia la
  cola propia de esa instancia, sin rama de cambio de composición. Una lectura
  `GET_ENCAPSULATED_RESPONSE` (`0xa101`) con cola vacía devuelve error USB
  (`EPIPE`), por lo que `EPIPE` al leer no implica por sí solo rechazo del envío
  anterior.

#### Reproducción offline del desensamblado (F25, F26, F27)

El inventario completo de tamaños y SHA-256 de los 17 artefactos públicos de
`01.015` se conserva en [F27](fuentes/F27.txt), el informe en
[F25](fuentes/F25.txt) y el desensamblador lineal ARM/Thumb en
[F26](fuentes/F26.txt) (`desensamblar_elf.py`, basado en `pyelftools 0.33` y
`capstone 5.0.7` tras extraer con `cabextract`, `unzip`,
`ubireader_extract_files 0.8.16` y `vmlinux-to-elf 1.4.0`). El script sólo lee
bytes de ELF `EM_ARM` little-endian (resuelve `.dynsym`/`.symtab`/`.plt` clásico,
literales `ldr [pc, ...]` en binarios no PIE y búsqueda `--referencias` de ramas
directas y palabras literales; nunca carga ni ejecuta código del firmware).

## Servicios QMI internos

`0xE3` corresponde a Quectel Common v6.1. `mbimd` traduce la operación FCC al
mensaje `0x003F`; ver [FCC](mbim-sim-fcc-datos.md). CTL USB rechaza reservas
de cliente con error 31 por ambas interfaces.

`/usr/bin/ql_qmi_service` (`13.808` bytes, compilado desde
`src/ql_file_qmi_handler.c`) implementa `0xE4` mediante QMI CSI
(`ql_qmi_file_{open,size,read,write,close,delete,seek,info}_req_handler`). El
proceso local podría alcanzar `/dev/at_mdm0`, pero CTL no anuncia ese servicio
entre los 28 y rechaza reservarlo por MI_00/MI_02. No confundir API privilegiada
local con servicio exportado por el puente USB.

F14 es un prototipo: propone `0xE4` y `/dev/smd8`, construye QMUX/TLV,
reserva clientes e intenta operaciones de archivo `0x0001/3/4/5`. Su
semántica de archivos era especulativa y la ruta fue superada por el análisis.
No ejecutar `consultar` ni `cambiar`, ni sustituir sólo la ruta por
`/dev/at_mdm0`. `diagnosticar` también envía CTL y reserva un cliente: no es
una lectura pasiva de sysfs. Se conservan todas sus funciones como referencia,
sin asumir validación del protocolo de archivos.

El servicio externo `0x4D` analizado sólo definía petición `0x003e` de flujo
e indicación `0x003f` de datos grandes; su consulta de mensajes devolvió error
57. También se clasificaron/consultaron `0x30`, `0x31`, `0x36` y `0x44` sin
encontrar AT, acceso EFS por nombre ni escritura de composición. No inventar
otras operaciones para simular un servicio no exportado.

## Procesos y almacenamiento persistente

Se localizaron `/dev/rebooterdev`, `/dev/at_mdm0`, `EDL-REBOOT` y
`usb_composition_switch` en `mbimd`, `reboot-daemon`, `diagrebootapp`,
`port_bridge` y scripts locales. `ql_usbcfg`/`usb_composition_switch` usan
`/dev/ql_usb` localmente. `qmuxbridge` enruta GPS/DPM/WDA, sin proporcionar
acceso USB arbitrario a QRTR interno. Falta el transporte que alcance esas
operaciones; tener su cadena de texto no es una ruta de ejecución.

La composición amplia Quectel `2c7c:030b` incluía DIAG/QDSS/GSer/CSer-AT/
MBIM/GPS/DPL. Valores persistentes bajo `/data/usb/` pueden sustituirla por
la composición OEM `2c7c:6008` RmNet. No cambiar VID/PID como reparación sin
conocer la configuración completa.

`AT+QCFG="usbnet"` actualiza el elemento 0 de `/proc/quec_rawdata`, una
estructura binaria de 236 bytes. No es un archivo de texto ni un byte USB
independiente. La rutina SBL siguiente lee otro elemento (10) con buffer
`0xFC`: no mezclar ambos formatos ni deducir offsets persistentes entre ellos.

## SBL: contador de reinicios y flag

En `sbl1.mbn` `_01.015` se documentó una rutina de 220 bytes:

```text
Dirección virtual 0x08020df8; offset 0x20df8
[Quectel] bootup now %d
abnormal_reboot_times:%d, dl_mode_flag:%d. switch to download mode.
Enter Quectel Download Mode
```

Reconstrucción: lee rawdata elemento 10 (`0xFC` bytes); byte 0 es contador,
byte 1 flag. Si contador ≥25 o flag=1, limpia ambos bytes, reescribe elemento,
limpia bit `0x10` de `0x0193d100`, espera 1.000.000 µs y entra en descarga.
En otro caso incrementa el contador y guarda.

La búsqueda descrita no encontró BL, salto, puntero, literal ni referencia
al inicio/interior de esa rutina, tampoco en el análisis lineal completo.
Sugiere código enlazado sin uso en ese flujo; no excluye matemáticamente una
llamada indirecta calculada. Por tanto no hay un trigger validado que justifique
25 cortes de alimentación. Escribir flag/rawdata tampoco es una alternativa
sin transporte y formato documentado.

## `appsboot`: teclas y otros modos

```text
Cadena: dload mode key sequence detected
0x87c35128: consulta evento 0x115
0x87c35560: si activo, consulta 0x116
Ambos activos: reinicio con motivo 0xF0000002
0x87c38d68: función que consulta el estado
0x87c9ef98: base del bitmap
```

No se encontró productor/escritor del bitmap en ese binario. Los 30 DTB
válidos de `sdxnightjar-boot.img` no contenían `linux,code` `0x115/0x116`;
sí códigos ordinarios `0x72/0x73` y `0x74` en algunas variantes. No se ha
demostrado que esos números internos sean códigos Linux ni qué señal física
los activa. No mapearlos a pines o botones de otro producto.

El binario también conservaba UART3, fastboot, recovery, PINTEST y debug.
Su existencia no demuestra que Lenovo exponga esas señales por el M.2.
Parchear firmware tampoco evita necesitar un canal de flash y puede ser
rechazado por firma OEM/arranque seguro.

## BIOS, USB y EC

Deshabilitar WWAN en BIOS hizo desaparecer el USB; reactivar y enviar el
primer MBIM_OPEN no restauró MBIM. Cambiar `WirelessWANAccess` por firmware
attributes mientras Debian corría guardaba el ajuste, sin desconectar el USB
en caliente. Requería pasar por firmware/arranque.

El ciclo de puerto hub sólo reenumeró el enlace; no se acreditó reinicio del
procesador/mbimd. F13 usaba puerto directo 4, ACPI `.PRT4`, helper ACL SPICE
y escritura EC `ec0/io`, offset WFWU `0xD8`:

```text
88 (30 ms), 66 (10 ms), 44 (500 ms), 33 (30 ms), 55 (70 ms), 77
```

También se mantuvo `0x88` diez segundos y restauró `0x77`. El USB no
desapareció por esa escritura; la reenumeración procedía del hub. La relación
con otra topología WWAN PCIe es una inferencia. La escritura EC volvió a `N`.
No volver a habilitarla ni ejecutar F13 para repetir una prueba ya negativa.

## Interfaz física, manual V1.0, fotos FCC y prueba en adaptador USB

### Especificación eléctrica y pinout M.2 (`Quectel_EM061K-GL_Hardware_Design_V1.0.pdf`)

Se revisaron íntegros tanto el manual preliminar del expediente FCC
(`EM061K-GL-Hardware-Design.pdf`, 2.094.601 bytes, SHA-256
`e18f512a90287586c1ed3ebefb801bebea545d9269a3ac4d2c2df14e90adb322`) como la
edición oficial **`Quectel_EM061K-GL_Hardware_Design_V1.0.pdf`** (publicada el
`2026-01-26`, 73 páginas, 2.172.285 bytes, SHA-256
`e8d34aa32de93163cd90eceacc0679848a8b1499787419942caf99250f7ba3a8`, localizada
a través de `/wp-json/wp/v2/media?search=EM061K`):

- **Cero pines EDL o UART de host en el conector M.2:** en las 73 páginas no
  aparece ninguna mención a `USB_BOOT`, `FORCE_BOOT`, `EDL`, `9008`, `Sahara`,
  `Firehose` ni `QDL`, ni existe UART AT TX/RX exportado en los 75 contactos.
- **Factor de forma y antenas:** tarjeta **M.2 Key B `3042-S3-B`**
  (`30,0 × 42,0 × 2,3 mm`, ~6,2 g, muesca en contactos `12–19`) con 4 conectores
  RF coaxiales tipo `20449-001E` (`2,0 × 2,0 mm`, 50 Ω: Main, Diversity/Rx2,
  MIMO1 y MIMO2/GNSS).
- **Mapa completo de los 75 contactos M.2 Key B:**
  - `VCC`: pines **`2, 4, 70, 72, 74`** (`3,135–4,4 V`, típico **`3,7 V`**,
    máximo absoluto `-0,3..4,7 V`, rizado ≤ 100 mV y típico ≤ 30 mV). El diseño
    de alimentación debe sostener **≥ 2,0 A continuos** y **≥ 3,0 A de pico**
    (apagado ~70 µA, reposo 1,69–3,79 mA, transmisión LTE típica ~600–700 mA
    con picos de hasta ~1,12 A, p. ej. en Banda 30). **Protección de NAND:** no
    cortar `VCC` en seco con el módulo encendido; bajar antes
    `FULL_CARD_POWER_OFF#` durante **> 1 s** para evitar corrupción de flash
    NAND/EFS.
  - `GND`: pines `3, 5, 11, 27, 33, 39, 45, 51, 57, 71, 73`. Muesca Key B:
    `12–19`.
  - `FULL_CARD_POWER_OFF#` (pin **6**, DI): pull-down interno de `100 kΩ`; nivel
    alto (`1,19–4,4 V`) enciende el módulo y nivel bajo (`≤ 0,2 V` durante
    ≥ 1 s) lo apaga. Temporización de arranque: `RESET#` sube ≥ 100 ms (`T1`)
    tras activar `FULL_CARD_POWER_OFF#` y el USB/sistema tarda **`T2 ≈ 13,7 s`**
    típicos en quedar operativo.
  - `RESET#` (pin **67**, DI, dominio 1,8 V): pull-up interno de `100 kΩ` a
    1,8 V; un pulso activo en bajo **≥ 200 ms** (típico 200–460 ms, excitador
    open-drain recomendado; no mantener en bajo durante el encendido) reinicia
    el módulo, **sin** activar EDL.
  - `USB_DP` (pin **7**) y `USB_DM` (pin **9**): USB 2.0 High-Speed (480 Mbps,
    impedancia diferencial `90 Ω ±10 %`). El manual exige reservar test points en
    ambas líneas exclusivamente para acceso/actualización USB 2.0, **no** como
    strapping de arranque.
  - `W_DISABLE1#` (pin **8**, modo avión RF, `AT+QCFG="airplanecontrol"`) y
    `W_DISABLE2#*` (pin **26**, inhibición GNSS): activos en bajo, pull-up
    interno `100 kΩ` a 1,8 V con adaptador de diodo para 1,8 V/3,3 V.
  - `DPR` (pin **25**, DI 1,8 V): entrada de reducción dinámica de potencia SAR
    corporal (activo en bajo según tabla SAR en EFS). **ADVERTENCIA DE DAÑO
    FÍSICO:** garantizar que **`DPR` (pin 25) y `USIM_DET` (pin 66) NO reciban
    pull-up alto antes del encendido ni mientras `FULL_CARD_POWER_OFF#` esté en
    bajo**, ya que inyectar corriente en dominios I/O de 1,8 V sin alimentar
    puede dañar permanentemente el módulo.
  - `WWAN_LED#` (pin **10**, OD, ≤ 10 mA), `WAKE_ON_WAN#` (pin **23**, OD, pulso
    bajo de 1 s ante URC/eventos) y `WLAN_PA_EN*` (pin **60**, DO 1,8 V,
    coexistencia).
  - `USIM1`: `36` `VDD` (1,8/2,95 V), `34` `DATA`, `32` `CLK`, `30` `RST`, `66`
    `DET` (1,8 V, `AT+QSIMDET`). `USIM2`/eSIM opcional (`*`): `48, 42, 44, 46,
    40` (dejar abiertos si se usa eSIM interna).
  - `CONFIG_[0..3]` (pines **`21, 69, 75, 1`**): cableados internamente como
    `NC, GND, NC, GND`, lo que codifica tipo **`WWAN – SSIC` / Port Config `2`**
    (definida por Quectel, USB 2.0).
  - Control RF opcional: `56` `RFFE_SCLK*`, `58` `RFFE_SDATA*` (MIPI 1,8 V) y
    `59, 61, 63, 65` `ANTCTL[0..3]*` (GPIO 1,8 V).
  - `NC` (`38, 68`) y `RESERVED` (`20, 22, 24, 28, 29, 31, 35, 37, 41, 43, 47,
    49, 50, 52, 53, 54, 55, 62, 64`): dejar estrictamente sin conectar; **nunca**
    puentearlos buscando EDL.

### Fotos internas FCC (`EM061K-GL-fotos-internas-FCC.pdf`)

El documento de fotografías internas sin blindaje del expediente FCC ID
`XMR2023EM061KGL2` / IC `10224A-23EM061KGL` (2 páginas, 403.846 bytes, SHA-256
`2c15de05185e5f9c13332dabb66499086f4c0ea65762d97fa8e2eb744b0df875`) confirma en
silicio real la arquitectura del diagrama funcional: baseband Qualcomm
**`SDX12`**, memoria **MCP ESMT (`2 Gb 8-bit NAND = 256 MiB` + `2 Gb 32-bit
LPDDR2`)** —corroborando físicamente el tamaño de `268.435.456` bytes de la
partición física `0`—, PMU, transceptor WTR, PA y modulador APT. Los pads
circulares visibles en el PCB carecen de serigrafía, por lo que no permiten
identificar `FORCE_USB_BOOT` ni UART sin el esquema confidencial
`EM061K-GL_SCH_V1.1` o trazado físico especializado.

### Prueba de aislamiento en adaptador externo M.2 Key B → USB (F22)

El 12 de diciembre de 2026 se extrajo físicamente la EM061K-GL del ThinkPad y se
conectó con su USIM a un anfitrión Linux mediante un adaptador externo **M.2 Key
B (3042) → USB** (`usb 3-2`, F22):

- **Requisitos del adaptador para pruebas fuera del portátil:** conector **Key B**
  (muesca en pines 12–13; descartar adaptadores NVMe **Key M** con muesca 59–60,
  adaptadores M.2 SATA sin USB y Wi-Fi Key A/E), fijación **3042**, ranura SIM
  y regulación de `3,7–4,0 V` con capacidad **≥ 1–2 A** (alimentación DC
  externa, cable USB en Y o puerto USB 3.0; los 500 mA de USB 2.0 y los LDO
  justos a 3,3 V son insuficientes ante picos TX). Un adaptador M.2 → USB **no
  fuerza EDL**.
- **Resultado idéntico fuera del portátil:** enumeró como `2c7c:6008`
  (`bcdDevice=5.04`) con la misma composición truncada (`MI_00` y `MI_02`, sin
  interfaz 1), firmware `EM061KGLAAR01A02M2G_01.015`, modo `low-power`
  (`HW restricted: no`) y **error QMI 47 (`UnknownError`)** ante
  `--dms-set-operating-mode=online`.
- **Visibilidad completa por `--device-open-proxy`:** mientras la apertura QMI
  directa falló por `CID allocation failed`, el modo proxy respondió en DMS
  (modelo, revisión, IMEI), UIM (`Card state: present`, `usim (2) ready`,
  `PIN1 disabled`) y NAS (`not-registered`, `Radio interfaces: 1`, RSSI vacío).
- **Conclusión definitiva de aislamiento:** el hardware del módem y el lector
  SIM están sanos, y tanto la composición USB truncada como el bloqueo
  `low-power` residen en la **NVM persistente del propio módulo**, quedando
  descartados el BIOS, SMBIOS, EC, ranura M.2 y sistema operativo del ThinkPad.

Referencias técnicas originales:

- [Manual oficial EM061K-GL Hardware Design V1.0](https://www.quectel.com/content/uploads/2026/04/Quectel_EM061K-GL_Hardware_Design_V1.0.pdf).
- [Hardware EM061K-GL en expediente FCC](https://fcc.report/FCC-ID/xmr2023em061kgl2/6647409.pdf).
- [AOSP LK, aboot de referencia](https://android.googlesource.com/kernel/lk/%2B/f8c7f3c1f17dece8b60fafabd0c23c5a73a360a7/app/aboot/aboot.c).
- [AOSP LK, inicialización de teclas](https://android.googlesource.com/kernel/lk/%2B/a0d1812c9ff224a574d57a164236479706732cb2/target/msm8974/init.c).

Las referencias describen contexto de análisis; no se han descargado o
revalidado al migrar este corpus.
