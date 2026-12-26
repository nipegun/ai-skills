# Firmware OEM, Sahara y Firehose

## Estado documentado y alcance

Fuentes principales F08, F09, F19, F20 y F04 §§13,16,17,20; ver [índice](indice-y-evidencias.md).
Se completaron auditoría sin escritura, diagnóstico de enlace y selección en
emulación. El intento autorizado del 16 de agosto de 2026 no produjo
`05c6:9008`. No se negoció Sahara, cargó el programador ni leyó, borró o
programó NAND. La copia de NAND de 256 MiB estuvo preparada; no se obtuvo.

La autorización y la excepción de alimentación de F09 pertenecen a aquella
sesión. La skill puede auditar un archivo solicitado sin otra confirmación;
para una operación real respetar el alcance y permiso de la sesión actual y
las condiciones técnicas que hagan posible esa operación.

## Paquetes identificados

| Dato | Versión instalada analizada | Paquete de actualización auditado |
|---|---|---|
| CAB | `EM061KGLAAR01A02M2G_01.015.01.015.cab` | `EM061KGLAAR01A02M2G_01.017.01.017.cab` |
| Bytes | 83.140.362 | 83.171.378 |
| SHA-256 | `d81ba1913b5b7c898f06020d85fe0a7b6d322d94de390e817906c377437543f3` | `0c8e154a5ec1f7daf10189ab74dd837e1018823f051d13a2c613647f1832ebfc` |

Los CAB, imágenes y binarios no estaban en el árbol integrado. El helper
`scripts/auditar_firmware.py --cab RUTA` compara tamaño y SHA-256 con los
valores del paquete `_01.017`; no descarga, abre USB ni afirma verificar firmas.
Para analizar los 14 archivos extraídos usar `--payload DIRECTORIO`.

El contenedor `_01.017` documentado tenía:

| Miembro CAB | Bytes |
|---|---:|
| `README` / `README.txt` | 868 |
| `firmware.jcat` | 27.109 |
| `firmware.metainfo.xml` | 5.954 |
| `firmware.zip` | 83.116.975 |

Metadatos declarados por el paquete `_01.017` (F20):

| Campo | Valor |
|---|---|
| Componente LVFS | `com.lenovo.quectel.em061kgl.firmware` |
| Versión | `EM061KGLAAR01A02M2G_01.017.01.017` |
| Fecha de release / urgencia | `2026-02-03` / `high` |
| Etiqueta Lenovo | `N4MWR02W` |
| Firma LVFS | `2026-02-17T09:43:30Z` |
| Instalación prevista | `fwupdmgr install` (`fwupd >= 1.4.5`) |
| GUIDs `flashed` declaradas | 52 (incluye `8de4c5fc-2ae8-5c18-8c52-847aa764ccc8`) |

La publicación LVFS indicaba el tamaño del ZIP, no el CAB; no confundir esa
diferencia con una suma incorrecta. JCat contenía sumas SHA-1/SHA-256 y firmas
GPG/PKCS#7. fwupd `2.0.20` informó `Trusted payload` y `Trusted metadata` en
la auditoría histórica. Un hash coincidente no sustituye a verificar confianza
con el almacén y herramientas adecuados en una sesión nueva.

| Miembro | SHA-1 | SHA-256 |
|---|---|---|
| `firmware.zip` | `a84d8122fb4268849607121eea4aa81845e7a0fc` | `fb61df94e7b673b1fc4532ab325ed1190a3b4893bbc03e68b4b6eb8110548a52` |
| `firmware.metainfo.xml` | `c95c51dd0d95a9b5e0837f30e92e14f679472c0b` | `0080586f3540f4b85b6fd63507bd18136cef2dd3078dcb9ea25695017fd335b7` |

Conservar la discrepancia editorial del metadato que menciona `01.016`:
nombre, versión estructurada, whitelist y hashes se correspondían con
`01.017`; no se encontró una carga mezclada. Revalidar el archivo concreto
aportado, sin asumir que cualquier paquete con nombre parecido coincide.

## Identidad y límite del transporte

```text
Destino: USB\VID_2C7C&PID_6008&REV_0504&CARRIER_ROW_GENERIC_3GPP
GUID:    8de4c5fc-2ae8-5c18-8c52-847aa764ccc8
Protocolo declarado: com.qualcomm.firehose
Métodos del modelo: firehose, sahara
```

La whitelist de Windows incluía `_01.015`. ModemManager `1.24.0` omitía el
operador en la identidad de firmware Quectel QMI por
`MM_IFACE_MODEM_FIRMWARE_IGNORE_CARRIER=TRUE`; en MBIM era `FALSE`.
fwupd recibía identidades USB genéricas sin la GUID del CAB. Por eso podía
autenticar el archivo y devolver `Device was not found`.

Además, la ruta Firehose/Sahara de fwupd `2.0.20` requería MBIM
(`FuMmMbimDevice`), QCDM (`FuMmQcdmDevice`) o AT (`FuMmFirehoseDevice`). QMI
se contemplaba para otros métodos, no ese salto Firehose. Forzar la GUID no
crearía un transporte ni solucionaría la identidad de operador de forma
legítima. Estos comportamientos están ligados a las versiones inspeccionadas;
para valorar una implementación posterior verificar su código primario.

## Qué demostró la emulación

La prueba oficial `Lenovo EM061KGL (MBIM -> EDL)` de fwupd `2.0.20` usaba CAB
`01.013` y una traza con MBIM/AT/red. Se documentaron tres ensayos aislados:

1. Traza y CAB `01.013`: ciclo emulado correcto.
2. Misma traza y CAB `_01.017`: selección correcta hasta la primera carga
   Firehose; los bytes nuevos diferían de la grabación `01.013`, como se esperaba.
3. Copia de la traza con identidad `ROW_GENERIC_3GPP`: seleccionó `_01.017`
   y alcanzó el mismo punto.

Esto valida selección de paquete offline, no entrada EDL desde el QMI real,
aceptación de Sahara por esta unidad ni resultado final MBIM. No se usó force
ni se modificó el CAB original.

## Secuencia oficial y límites de entrada

```text
MBIM -> Quectel QDU Reboot Type EDL -> 05c6:9008
     -> Sahara -> autenticar y cargar programador OEM en RAM
     -> Firehose NAND -> borrados -> programaciones -> reinicio
```

El constructor analizado era `mbim_message_qdu_quectel_reboot_set_new()` con
`MBIM_QDU_QUECTEL_REBOOT_TYPE_EDL`. No existe un QMI QDU equivalente en las
herramientas inspeccionadas: `0x1A` es WDA.

La vía alternativa requiere un puerto QCDM auténtico. Su trama documentada
`4b 65 01 00 54 0f 7e` se conserva para entender el protocolo. Los tres envíos
por WDM/control MI_00/control MI_02 fallaron; no repetir sobre un canal elegido
a ciegas. El helper de EDL original está archivado como texto.

## Condiciones de una operación real

Preparar primero identidad de unidad/variante, transporte soportado, integridad
y firmas, suministro estable y suspensión deshabilitada. Necesitar una entrada
EDL reproducible y un método validado de volver a EDL si se pierde el arranque
normal. Comprobar la aceptación del programador OEM en RAM antes de borrar.

Diseñar y validar una copia de regiones persistentes antes de escribir;
registrar si una copia no se puede obtener en lugar de afirmar que existe.
La lectura de NAND física 0 planificada fue 131.072 sectores de 2.048 bytes
(268.435.456 bytes, 256 MiB), no una medida nueva de capacidad del hardware.
Coordinar los consumidores del puerto y su restauración. Tener autorización
actual que abarque el borrado/programación y sus limitaciones concretas.

### Procedimiento estructurado en cinco fases (F19)

Cuando exista entrada EDL reproducible (`05c6:9008`, o `2c7c:9008` en variantes
reconocidas por las herramientas OEM) y una herramienta Firehose validada para la
extensión Quectel, respetar este orden estricto sin saltar fases:

1. **Preparación del anfitrión:** alimentación estable (cargador conectado y
   batería > 50 %, o fuente DC dimensionada), suspensión bloqueada
   (`systemctl mask sleep.target suspend.target`) y consumidores detenidos
   (`systemctl stop ModemManager`).
2. **Fase 1 — Identidad e integridad:** confirmar modelo (`--dms-get-model`),
   revisión de partida (`--dms-get-revision`), presencia USB (`2c7c:6008`) y
   SHA-256 exacto del CAB antes de actuar. Si alguno difiere, detenerse.
3. **Fase 2 — Entrada en EDL:** criterio único de avance: reenumeración en modo
   descarga (`05c6:9008`). Si se parte de MBIM funcional, verificar la sintaxis
   real de `mbimcli` instalada (`mbimcli --help-all`) en lugar de inventar
   argumentos. Sin enumeración EDL, detenerse sin intentar programar.
4. **Fase 3 — Copia íntegra de NAND (obligatoria antes de escribir):** volcar la
   partición física `0` completa (`131.072` sectores × `2.048` B =
   `268.435.456` bytes, 256 MiB) mediante un XML de sólo lectura
   (`read-nand0.xml`), comprobar que `nand0.bin` mide exactamente `268435456`
   bytes, registrar su SHA-256 y guardar copia fuera del equipo antes de pasar a
   la Fase 4.
5. **Fase 4 — Escritura:** ejecutar `firehose-rawprogram.xml` únicamente con una
   herramienta que transmita los cinco atributos Quectel de `rawdata`, incluya
   `physical_partition_number` en los 13 borrados normales, no invente
   `last_sector`, acepte `program` sin `label` y sincronice lecturas antes del
   primer borrado. No interrumpir ni desconectar (la ventana entre el borrado
   inicial de sectores `0–639` y la programación final de `sbl1.mbn` en el
   sector `0` deja el arranque normal incompleto).
6. **Fase 5 — Verificación tras reinicio:** comprobar reenumeración USB, nueva
   revisión (`--dms-get-revision`) y reconocimiento en `mmcli -L`. Si actualiza
   a `01.017` pero continúa en RmNet y `low-power`, **no reflashear en bucle**;
   registrar el estado e investigar.

Ni pin 67 `RESET#` ni pin 6 `FULL_CARD_POWER_OFF#` equivalen a un punto EDL.
Los contactos RESERVED/NC se dejan sin conectar. El esquema específico
`EM061K-GL_SCH_V1.1` se describía confidencial; el corpus no aporta punto de
prueba, nivel ni secuencia reproducibles. No trasladar instrucciones
`USB_BOOT`/`VDD_EXT`/1,8 V de otro módulo.

## XML propietario y ventana de fallo

El XML combina una orden Quectel con 13 borrados NAND y 13 programaciones,
sin `patch`. La primera orden es:

```xml
<erase a_rawdata_start_sector="13952" b_rawdata_num_sector="512"
       c_project_name="EM061KGL" d_project_type="STD" vendor="quectel" />
```

No declara tamaño de sector: conservar los cinco atributos, no convertir
13952/512 en una dirección física ni sustituir por un erase genérico.
fwupd `2.0.20` reconocía esa extensión. Podría reconstruir configuración
persistente, pero no demuestra que el resultado final sea `usbnet=2`.

El programador `firehose-prog.mbn` se describió como ELF ARM 32 bits estático,
entrada `0x08005800`, con tres certificados X.509. Esto es coherente con firma
OEM, no una aceptación Sahara comprobada en la unidad.

fwupd procesaba todos los erase antes de los program. Se borraría la región
0–639 que contiene `sbl1`, y `sbl1.mbn` se programa el último. Un corte en esa
ventana puede eliminar el arranque normal y exigir ROM EDL para recuperación.

F09 describe una compilación local de qdl (hash omitido en la copia
distribuible):
preservaba atributos Quectel, physical partition, ausencia de last_sector,
program sin label, lectura/sincronización antes de borrado y validate-only.
El código/parches no estaban presentes; el hash no permite reconstruirlos.
El qdl genérico de aquella versión no interpretaba correctamente la extensión.
El auditor nuevo sólo inspecciona archivos: no sustituye a una herramienta
Firehose ni transmite su plan.

## Respuesta ante fallos

| Fase | Estado que debe distinguirse | Respuesta razonada |
|---|---|---|
| Antes de EDL | No ha habido escritura NAND | Registrar el bloqueo, detener el avance destructivo |
| EDL, antes del primer borrado | NAND todavía sin modificar por este procedimiento | Usar salida/reinicio previamente validados; no suponer un brick |
| Tras iniciar borrados o durante programación | Firmware parcial y arranque normal no fiable | Conservar alimentación y recuperación EDL; usar el plan OEM completo validado |
| Después de programar, antes de reinicio | Carga posiblemente completa | Capturar estado y usar el reinicio previsto |
| Arranca pero sigue RmNet | Posible actualización sin restauración de composición | Inspeccionar el resultado; no reflashear otra vez automáticamente |

El paquete firmado no elimina cortes, pérdida de identidad durante cambio USB,
borrados persistentes propietarios ni errores de interpretación XML. Mantener
el original intacto y no cambiar imágenes aisladas, XML ni programador para
forzar la operación.

## Auditoría reproducible sin hardware

El perfil [firmware-01.017.json](firmware-01.017.json) conserva las tablas
numéricas del corpus. `scripts/auditar_firmware.py` contrasta archivos y el
plan semántico, detecta salidas del directorio, tamaño/sector incoherente,
solapamientos y pérdida de atributos Quectel. No verifica aceptación Sahara,
firmas, calibraciones ni éxito de un flasheo.

La auditoría histórica usó `sha256sum`, `cabextract -t`,
`fwupdmgr get-details`, `fwupdtool get-details`, `unzip -t` y estado de
firmware en ModemManager. La auditoría criptográfica offline completa del
12 de diciembre de 2026 (F20) verificó además las firmas desacopladas de
`firmware.jcat` con `jcat-tool` (`0.2.3`), `gpg` y `openssl`:

- **Firma GPG:** clave RSA `3FC6B804410ED0840D8F2F9748A6D80E4538BAC2`
  (`Linux Vendor Firmware Service <sign@fwupd.org>`), distribuida en Debian bajo
  `/etc/pki/fwupd/GPG-KEY-Linux-Vendor-Firmware-Service` (un keyring temporal sin
  web-of-trust muestra aviso de clave no certificada sin invalidar la firma
  criptográfica).
- **Firma PKCS#7:** certificado `CN=fwupd.org 2025` emitido por
  `CN=LVFS CA, O=Linux Vendor Firmware Project`, validado contra
  `/etc/pki/fwupd/LVFS-CA.pem`. Con `openssl cms -verify` es imprescindible
  añadir `-binary -purpose any` porque el certificado de firma de firmware no es
  de propósito S/MIME.

Receta reproducible offline (sin abrir el módem):

```bash
cabextract -d cab EM061KGLAAR01A02M2G_01.017.01.017.cab
sha256sum EM061KGLAAR01A02M2G_01.017.01.017.cab cab/firmware.zip cab/firmware.metainfo.xml
jcat-tool info cab/firmware.jcat
jcat-tool export cab/firmware.jcat
gpg --verify firmware.zip.asc firmware.zip
openssl pkcs7 -in firmware.zip.p7b -inform PEM -outform DER -out fw.p7b.der
openssl cms -verify -in fw.p7b.der -inform DER -content firmware.zip \
    -CAfile /etc/pki/fwupd/LVFS-CA.pem -binary -purpose any -out /dev/null
python3 scripts/auditar_firmware.py --cab EM061KGLAAR01A02M2G_01.017.01.017.cab
python3 scripts/auditar_firmware.py --payload DIRECTORIO_ZIP_EXTRAIDO
```

Si se repite con binarios aportados, separar las
operaciones offline de toda herramienta que pueda abrir el módem.

Las tablas exactas del inventario y rangos auditados se incorporan debajo.

## 6. Inventario de la carga Firehose

El ZIP contiene 14 archivos. Todos los nombres utilizados por
`firehose-rawprogram.xml` existen y no sobra ninguna imagen de partición.

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| `partition_complete_p2K_b128K.mbn` | 8.192 | `830f3e82653412ac4e5fdb732328bbaa8a5894ed4a4024a5acdc3c34c803aaeb` |
| `tz.mbn` | 1.034.240 | `f400312ba3e47d3fb0318d209d90dff6a6b0f0c6f4ea163a65fafc0871afceb9` |
| `devcfg.mbn` | 40.960 | `17108fc8a4ed119cf9163beecbeb909fc9a6d5ce579942a02fd671c80f9cec94` |
| `rpm.mbn` | 167.936 | `e5acfaed2d18a426d1bb41a7ffca605c4bb2ce382028bb712d686c04e34a3ffb` |
| `appsboot.mbn` | 595.968 | `6fe169ebd3849dab76cfd24cc2a39c991b57202e70471ff3093a5696e954d0b5` |
| `sdxnightjar-boot.img` | 8.343.552 | `6982cbfbd950f14bd98ffecb02a9dac7ccf98aed07efedbb8864c8fc62ac60b1` |
| `NON-HLOS.ubi` | 38.404.096 | `77e7483b77fc3265e4b13390eac647194608e3a21459d1003250a0443a127593` |
| `sdxnightjar-recoveryfs.ubi` | 11.796.480 | `60704fa96cab56f55ffc867457b7f79ac5cef16fe33030a6a8a6391151bf0bc3` |
| `ql-mbn.ubi` | 2.883.584 | `a44403636dd2bb42cc705b5af8f9d94d042dbcafcc40f2f47fba6e878b7463a0` |
| `sdxnightjar-sysfs.ubi` | 42.729.472 | `b175c50551837a60f5fd57e1ff337888ccb8272e5ffde21824f94b6c41976252` |
| `usrdata.ubi` | 1.966.080 | `aaad9d19c39eab5d5714f7662e605f03973018fd5bb223093cf5b00153ba6676` |
| `sbl1.mbn` | 247.808 | `654f718bc8bd466e4c9eaddea91e3774e2698c2c851aee5b42a2751cf3557fd2` |
| `firehose-rawprogram.xml` | 4.207 | `7f9963e318f4e9c10481aad0b499cd3a174962b612d2fb796791419a90b6796e` |
| `firehose-prog.mbn` | 141.676 | `60372b8c6efbc830cb40c3e066001f7bf8cc4b3881f25f543ece8cb7908bbddc` |

`firehose-prog.mbn` es un ELF ARM de 32 bits, estático, con punto de entrada
`0x08005800`. Contiene tres certificados X.509 incrustados. Esto es coherente
con un programador firmado por el OEM que Sahara debe autenticar, aunque su
aceptación real por esta unidad sólo podrá comprobarse cuando exista una
sesión EDL segura.

## 7. Auditoría de `firehose-rawprogram.xml`

La carga describe almacenamiento NAND con sectores de 2.048 bytes y bloques
de 64 páginas, es decir, 128 KiB por bloque. Todas las operaciones normales se
dirigen a la partición física `0`.

Resumen:

| Tipo de operación | Cantidad |
|---|---:|
| Borrado especial Quectel de `rawdata` | 1 |
| Borrados NAND normales | 13 |
| Programaciones | 13 |
| Parches posteriores | 0 |

### 7.1. Orden especial de Quectel

El primer elemento es:

```xml
<erase a_rawdata_start_sector="13952"
       b_rawdata_num_sector="512"
       c_project_name="EM061KGL"
       d_project_type="STD"
       vendor="quectel" />
```

Es una orden propietaria que el programador interpreta, no un borrado NAND
normal. El elemento no declara `SECTOR_SIZE_IN_BYTES`, por lo que no se deben
convertir esos dos números a direcciones físicas ni sustituirlo por una orden
genérica. La implementación `qc-firehose` de fwupd 2.0.20 reconoce y conserva
expresamente los cinco atributos usados aquí.

La existencia de esta orden hace plausible que el paquete reconstruya datos de
configuración persistente, incluida la composición USB, pero el XML no explica
el formato de `rawdata` ni el valor predeterminado final. No demuestra por sí
solo que el resultado sea MBIM.

### 7.2. Borrados NAND normales

| Inicio (sector) | Sectores | Bytes |
|---:|---:|---:|
| 0 | 640 | 1.310.720 |
| 640 | 640 | 1.310.720 |
| 9.984 | 1.152 | 2.359.296 |
| 11.136 | 512 | 1.048.576 |
| 14.592 | 512 | 1.048.576 |
| 15.104 | 768 | 1.572.864 |
| 15.872 | 5.632 | 11.534.336 |
| 21.504 | 28.160 | 57.671.680 |
| 51.968 | 5.632 | 11.534.336 |
| 57.600 | 6.912 | 14.155.776 |
| 64.768 | 5.120 | 10.485.760 |
| 69.888 | 33.280 | 68.157.440 |
| 103.168 | 27.904 | 57.147.392 |

Total de los borrados normales: 116.864 sectores, equivalentes a
239.337.472 bytes. Este total no incluye la orden especial de `rawdata`.

### 7.3. Programaciones

| Orden | Archivo | Inicio-final | Sectores | Bytes escritos |
|---:|---|---:|---:|---:|
| 1 | `partition_complete_p2K_b128K.mbn` | 640-643 | 4 | 8.192 |
| 2 | `tz.mbn` | 9.984-10.488 | 505 | 1.034.240 |
| 3 | `devcfg.mbn` | 11.136-11.155 | 20 | 40.960 |
| 4 | `rpm.mbn` | 14.592-14.673 | 82 | 167.936 |
| 5 | `appsboot.mbn` | 15.104-15.394 | 291 | 595.968 |
| 6 | `sdxnightjar-boot.img` | 15.872-19.945 | 4.074 | 8.343.552 |
| 7 | `NON-HLOS.ubi` | 21.504-40.255 | 18.752 | 38.404.096 |
| 8 | `sdxnightjar-boot.img` | 51.968-56.041 | 4.074 | 8.343.552 |
| 9 | `sdxnightjar-recoveryfs.ubi` | 57.600-63.359 | 5.760 | 11.796.480 |
| 10 | `ql-mbn.ubi` | 64.768-66.175 | 1.408 | 2.883.584 |
| 11 | `sdxnightjar-sysfs.ubi` | 69.888-90.751 | 20.864 | 42.729.472 |
| 12 | `usrdata.ubi` | 103.168-104.127 | 960 | 1.966.080 |
| 13 | `sbl1.mbn` | 0-120 | 121 | 247.808 |

El total programado, contando las dos copias de la imagen de arranque, es
116.561.920 bytes.

Comprobaciones realizadas:

- el tamaño de cada archivo es exactamente `sectores × 2.048`;
- cada intervalo programado está contenido en un intervalo borrado;
- ningún intervalo programado se solapa con otro;
- la doble escritura de `sdxnightjar-boot.img` es deliberada y usa regiones
  distintas;
- no existe ninguna imagen de partición sin referenciar;
- el XML no contiene operaciones `patch`.

