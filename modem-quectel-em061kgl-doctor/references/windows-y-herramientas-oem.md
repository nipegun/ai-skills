# Windows y herramientas OEM

## Alcance y fuentes

F04 consolida también Debian y reversing; su título no limita su alcance a
Windows. F21 incorpora la investigación exhaustiva en Windows 11 (VirtualBox
EFI + SMBIOS Lenovo, servicios OEM y reversing/ejecución de
`FWUpgradeToolEM061KGL.exe`) del 12 de diciembre de 2026. F05–F07 y F09
contienen contexto adicional. Ver [índice de evidencias](indice-y-evidencias.md).
No existe una dependencia de Windows o de una VM para usar esta skill; respetar
el sistema que el usuario elija.

## QSwitchPortTool 1.3

Se documentó la descarga autenticada del paquete Quectel
`QSwitchPortTool_V1.3_EN`, su guía V1.0 y el ejecutable x64:

```text
SHA-256 QSwitchPortTool_x64.exe:
42632fe8c88be4ad476bf6b04c65aa7cac2f44419534d71fdda17897c326cc38
```

La guía incluía EM061K y modos `MBIM Only`, `MBIM + GPS`, `All Port`.
El modo extendido solicitaba `CID (HEX)` y `Data (HEX)` proporcionados por
Quectel; no documentaba una recuperación genérica desde una unidad sin
AT/DM/MBIM.

La prueba sobre la composición RmNet, con controladores OEM/Quectel en Windows
11, identificó `USB\VID_2C7C&PID_6008&MI_00` y falló:

```text
GetDeviceService() failed
qbi_uuid={6427015F-579D-48F5-8C54-F43ED1E76F83}
hr=0x80070032
Command session is not open
Switch mbim + gps mode failed
```

`All Port` también falló. El análisis estático encontró Windows Mobile
Broadband/MBN Device Services contra esa UUID, sin una rama QMI/WinUSB/libusb
directa que abriera el RmNet actual. Cambiar drivers, Wine o SMBIOS no crea el
Device Service MBIM que no se publica. No repetir bajo esas mismas premisas
ni inventar `CID/Data`.

Si la unidad vuelve a publicar MBN/MBIM, la aplicabilidad de QSwitch cambia:
verificar el transporte y versión actuales antes de valorar un uso nuevo.

## Controladores, enumeración Windows 11 y SMBIOS EFI

En Windows 11 (`build 10.0.26300`, F21) la composición RmNet `2c7c:6008`
enumera únicamente cuatro nodos en el Administrador de dispositivos, sin ningún
puerto COM ni AT:

| Dispositivo en Windows | Interfaz | Clase |
|---|---|---|
| `Quectel USB Composition device` | Dispositivo raíz | USB |
| `Quectel Wireless Ethernet Adapter` | `MI_00` | Net (RmNet) |
| `Quectel QMUX Interconnect with Services` | `MI_02` | System |
| `Quectel(R) Location` | — | Sensor (GPS) |

El subsistema MBN reconoce la interfaz («Listo para activarse y registrarse»,
firmware `EM061KGLAAR01A02M2G_01.015`), pero informa **señal 0 % (−113 dBm)** y
crea un perfil autoprovisionado con **`Id. de suscriptor` y proveedor vacíos**
porque la radio permanece en `low-power`.

Los paquetes OEM en `DriverStore` incluyen `qcgnss.inf` (Sensor),
`qusbccgp.inf` (USB), `qcser.inf` (Ports), `qcmdm.inf` (Modem), `qdbusb.inf`
(USBDevice), `qcwifinotifiersrvc.inf` (SoftwareComponent) y
`quectelfwupdatedriverem061kgl.inf` (Firmware). `qusbccgp.inf` delega en el
controlador compuesto estándar de Windows y no modifica `usbnet`. `qcser.inf`
declara expresamente las interfaces serie esperadas:

```text
Quectel_DM_Port   = USB\VID_2C7C&PID_6008&MI_03
Quectel_NMEA_Port = USB\VID_2C7C&PID_6008&MI_04
Quectel_AT_Port   = USB\VID_2C7C&PID_6008&MI_05
```

La unidad sólo publica `MI_00` y `MI_02` (faltan `MI_01`, `MI_03`, `MI_04` y
`MI_05`). Instalar un INF no crea endpoints que el firmware no exporta.

### Reglas de SMBIOS Lenovo en VirtualBox con EFI (F21)

F02/F06 registran pruebas tempranas de SMBIOS en VirtualBox y su posterior
limpieza; F21 documenta las reglas exactas para replicar la identidad SMBIOS de
un ThinkPad L14 Gen 6 (`21SE` / `21SECTO1WW`) en una VM VirtualBox con firmware
**EFI** y Secure Boot:

- Las claves `extradata` deben escribirse bajo
  `VBoxInternal/Devices/efi/0/Config/`. Aplicarlas bajo `pcbios` en una VM EFI
  rompe el arranque (`BootDevice0`).
- El nombre exacto de la clave de SKU es **`DmiSystemSKU`** (`SKU` en
  mayúsculas); `DmiSystemSku` no existe y aborta el inicio de la VM.
- Para que VirtualBox genere la tabla SMBIOS Type 4 (`DmiProcManufacturer`,
  `DmiProcVersion`) es imprescindible fijar **`DmiExposeProcInf=1`** (junto con
  `DmiUseHostInfo=1`). El CPUID del procesador se hereda por otra capa mediante
  `cpu-profile="host"`.
- Con la identidad completa aplicada, Windows y los servicios OEM ven la
  plataforma Lenovo auténtica, lo que permitió descartar definitivamente que el
  bloqueo fuera de autenticación SMBIOS o CPUID.

El rechazo de soporte Quectel/Lenovo y la decisión de mantener investigación
técnica autónoma constan en F07 y F24. Mantenerlos como historia: no enviar
mensajes a soporte como efecto de leer la skill.

## Servicios OEM en Windows (DPR, MAService y QService)

La prueba con SMBIOS Lenovo validado (F21) caracterizó los tres servicios del
paquete OEM:

1. **`QUECTELDPRSVCEM061KGL` (DPR Service):** implementa **reducción dinámica de
   potencia (SAR)** corporal, **no** desbloqueo FCC. Construye órdenes AT sobre
   MBIM (`at+qcfg="sarcfg",...`, `AT+QCFG="SAR_DSI",...`, `at+qsar=...,1`,
   `AT+QNVR=7297,0`) y reinicia el módulo. Sin SMBIOS Lenovo informa
   `Quectel MBIM Devcie not Exist, retry`; con SMBIOS Lenovo detecta
   `ThinkPad L14 Gen 6` (`cpu type 21SE`), busca
   `EM061KGL__ThinkPad L14 Gen 6__21SE.bin` dentro de `xml_config.zip` (39
   perfiles) y termina con `find 0 file by project name`.
2. **`QuectelModemAuthSvsEM061KGL` (MAService):** servicio sin interfaz CLI que
   valida la plataforma por SMBIOS. Con SMBIOS Lenovo supera la verificación
   (`project_name_ = ThinkPad L14 Gen 6`, `VerifyPlatform return = true`,
   `VerifyPlatform pass`), pero finaliza inmediatamente con
   **`isFccMode = false , exit`** sin crear sus tareas internas
   (`CHANGE_USB_MODE`, `CHECK_STATUS`, `QUICK_BOOT`, `UNZIP_FIRMWARE`,
   `UPGRADE`, `UPGRADE_FROM_EDL`, `UPGRADE_FROM_NORMAL`).
3. **`QServiceEM061KGL` (`QServiceEM061KGL.exe`, 857.736 bytes):** servicio
   orquestador del repositorio `quectelfwupdatedriverem061kgl.inf_amd64_*`. Al
   registrarlo y arrancarlo bajo demanda descomprime `firmware.zip`
   (`82.997.605` bytes → `EM061KGLAAR01A02M2G_27.zip`), instancia
   `CTaskZipMd5Check`, `CTaskUnzipFirmware`, `CTaskCheckStatus`,
   `CTaskDealTestProfile` y `CTaskUpgradeFromNormal`, y queda bloqueado en bucle
   (150 reintentos) con **`GetSimHomeProviderId return false`** porque MBN no
   obtiene el `Id. de suscriptor` mientras el módulo está en `low-power`.

## Paquete de actualización Windows y `FWUpgradeToolEM061KGL.exe`

El repositorio del driver de firmware contiene:

| Archivo | Bytes | Función |
|---|---:|---|
| `firmware.zip` | 82.997.605 | Contenedor de `EM061KGLAAR01A02M2G_27.zip` (`01.017.01.017`) |
| `firmware_md5.txt` | 34 | MD5 del ZIP |
| `ImageInfo.xml` | 1.300 | Manifiesto (`EM061KGLAAR01A02M2G_27`, whitelist incluye `01.015.01.015`) |
| `FWUpgradeToolEM061KGL.exe` | 724.664 | Herramienta CUI oficial de cambio de modo y flasheo |
| `QServiceEM061KGL.exe` | 857.736 | Servicio orquestador |
| `WUProgressCtlEM061KGL.exe` | 3.060.896 | Control de progreso para Windows Update |
| `Version.exe` | 132.232 | Utilidad auxiliar de versión |

Al extraer `EM061KGLAAR01A02M2G_27.zip` aparecen `contents.xml` (SDX12, NAND),
`update\firehose\` (`prog_nand_firehose_9x55.mbn` +
`rawprogram_nand_p2K_b128K_update.xml`), `update\modem_only\`, `update\wu\`
(`prog_s.bin` / `prog_e.bin`) y las imágenes `.mbn`/`.ubi`. El XML de Firehose
incluye exactamente el **mismo borrado propietario Quectel de `rawdata`**
(`13952` / `512`, `EM061KGL`, `STD`, `quectel`) que el CAB de LVFS.

### Invocación, reversing y fallo en `ChangeUsbMode` (F21)

`FWUpgradeToolEM061KGL.exe` es un binario de consola (`Windows CUI`, requiere
administrador) que incorpora la pila completa `CFirehoseUsb`,
`QSaharaProtocol` y `QFirehoseProtocol`, además de `QUSBDevice::SwitchToEDLMode`
(trama QCDM `4B 65 01 00 54 0F 7E` cuando existe puerto COM DIAG, probada sin
éxito sobre los tres transportes en F11; ver
[historial](historial-y-vias-descartadas.md)) y soporte para ambos PID EDL
(`05c6:9008` y `2c7c:9008`).

El análisis con `pefile` y `capstone` identificó su cadena `getopt`
**`f:p:z:v:m:h:r`**:

- **`-f "<ruta_update_firehose>"`** es obligatorio (`firehose_dir`); sin `-f`
  termina inmediatamente con `firmware_dir is NULL`.
- **`-m <1..6>`** selecciona el modo objetivo en `CMbnWinRtHelper::ChangeUsbMode`.

Al ejecutarse con `-f` apuntando a `update\firehose`, la herramienta detecta
`USB\VID_2C7C&PID_6008&REV_0504&MI_02` (`bQuectelUsbExist = true`), comprueba
que no existe puerto de actualización (`CFirehoseUsb::FindUpgradePort` →
`port list size:0`), informa `MBIM Exist` y `AT not exist`, e invoca
`CMbnWinRtHelper::ChangeUsbMode`, abortando con **`exception other`** sin
escribir nada en el módem.

El desensamblado de `CMbnWinRtHelper::ChangeUsbMode` muestra que:

1. Llama a `IMobileBroadbandModem::GetDeviceService` para el GUID Quectel
   `{6427015F-579D-48F5-8C54-F43ED1E76F83}`.
2. Abre sesión (`OpenCommandSession()`) y envía `SendSetCommand` con la carga
   según el modo `-m`:

| Modo interno | Carga enviada (bytes) |
|---|---|
| `QUECTEL_USB_MODE_ALL_PORT` | Sin comando propio |
| `QUECTEL_USB_MODE_MBIM_ONLY` | `20 20` |
| `QUECTEL_USB_MODE_REBOOT` | 12 bytes (con `11`) |
| `QUECTEL_USE_MODE_GPS_AND_MBIM` | `11 11` |
| `QUECTEL_USE_MODE_GPS_AND_MBIM_AND_RESET` | 12 bytes (con `12`) |
| `QUECTEL_USE_MODE_QDLOADER` (`-m 6`) | **`11 00 00 00`** (4 bytes) |

El fallo se produce exactamente en **`GetDeviceService`**: el `HRESULT` de error
se lanza mediante `winrt::throw_hresult` y el `catch` genérico imprime
`exception other` (con `-m 6` reintenta en bucle cada ~1,5 s en esa misma
llamada). La composición RmNet truncada no publica el Device Service Quectel, de
modo que tampoco en Windows existe canal por software para entregar la orden de
transición a DM o `9008`.

## Artefactos y verificación futura

Los ejecutables, guía, log `QSwitchPortTool_x64.log`,
drivers, XML y ZIP Windows no estaban en el árbol revisado. Se conservan las
conclusiones y hashes escritos; no afirmar que se han incluido los binarios.
Para revalidar una herramienta aportada por el usuario, comparar identidad,
versión, integridad y protocolo, sin asumir que otra compilación tiene las
mismas rutas internas.

Referencias originales de contexto:

- [Quectel EM061K-GL](https://www.quectel.com/product/lte-a-em061k-gl/).
- [Paquete Lenovo de Windows](https://support.lenovo.com/es/es/downloads/ds576118).
- [Caso Quectel de recuperación y firmware](https://forums.quectel.com/t/em061k-gl-firmware-official-flashing-instructions/53399).

Estas URL se preservan del corpus; no se han vuelto a comprobar al integrar
la skill. Para afirmar información actual, consultar fuentes primarias.
