# Historial, discrepancias y pruebas cerradas

## Cómo utilizar la evidencia

Los F01–F41 (41 fuentes originales, 12.501 líneas) y A01–A02 (704 líneas
auxiliares) del [índice](indice-y-evidencias.md) recogen tanto la tanda inicial
de agosto/noviembre de 2026 como el análisis del rootfs/kernel `01.015`, la
auditoría criptográfica `01.017`, la investigación completa en Windows 11 y la
prueba física de aislamiento en adaptador externo M.2 Key B → USB de diciembre
de 2026. Las copias están incorporadas a la skill, con credenciales y datos
personales sustituidos por marcadores. Las fechas y palabras «actual»,
«instalado», «pendiente» o «autorizado» de una copia describen su sesión.

Clasificar al razonar:

- **Observación histórica en hardware:** respuesta, error, descriptor o
  resultado que el corpus registra como medido. No se ha vuelto a medir aquí.
- **Análisis estático documentado:** funciones, estructuras y rutas deducidas
  de los binarios descritos. Esos artefactos no están todos disponibles.
- **Inferencia:** explicación causal compatible con datos sin observación
  directa, como la relación entre low-power y el EFS de esa unidad.
- **No demostrado:** mecanismo posible sin transporte/trigger validado.
- **Estado de sesión:** perfiles, unidades, versiones, batería y permisos,
  que no se heredan como estado actual o autorización.

Las restricciones de repetición se aplican a las mismas premisas probadas.
Una nueva composición, versión o documentación puede justificar una hipótesis
distinta; registrar qué cambió y empezar por su comprobación menos invasiva.

## Cronología útil

| Etapa documentada | Resultado |
|---|---|
| Antes de RmNet | La misma unidad funcionó por MBIM/cdc_mbim con datos reales; se resolvió un caso PIN2/FDN |
| Cambio desde Debian | Se envió AT por MBIM/QDU y se guardó `usbnet=0`; desapareció el canal de vuelta |
| 6–10 de agosto de 2026 | Rescate de MI_00 con tratamiento DTR y descubrimiento de QMUX por MI_02; radio siguió low-power |
| Arranque limpio y BIOS, 15–16 de agosto | Sin clientes QMI, primer MBIM_OPEN por MI_02 y luego MI_00 terminó en EPIPE |
| 16 de agosto, auditoría | CAB/firmas/identidad/XML y selección de `_01.017` en emulación revisados |
| 16 de agosto, intento operativo | QCDM por tres transportes y DMS de descarga fallaron; no hubo EDL/Sahara/NAND |
| Limpieza documentada | Se retiraron automatizaciones y perfiles experimentales; ec_sys volvió a N |
| 30 de agosto, consolidación Windows | QSwitch falló por Device Service ausente; se completó reversing de `_01.015` |
| 30 de agosto, F02 | Describe apagado tras reset de fábrica: siguió RmNet y radio bloqueada |
| 17 de noviembre de 2026 (F23–F41) | Inspección pasiva/root y rescate QMI DTR temporal con reversión limpia; borrador a soporte descartado (directiva de investigación autónoma); extracción del rootfs y kernel `5.4.219-perf` de `01.015` (hueco `f0`/`f2` en `/sbin/usb/compositions/Quectel` y separación `qti`/`qmuxbridge`/`mbimd`) |
| 12 de diciembre de 2026, auditoría CAB (F19, F20) | Verificación criptográfica GPG/PKCS#7 offline de `01.017` (`com.lenovo.quectel.em061kgl.firmware`, 52 GUIDs `flashed`) y procedimiento de 5 fases con copia previa de NAND de 256 MiB |
| 12 de diciembre de 2026, Windows 11 OEM (F21) | VM EFI con SMBIOS Lenovo validado (`VerifyPlatform pass`): `DPRService` es SAR y carece de perfil `21SE`, `MAService` sale por `isFccMode=false`, `QService` cicla en `GetSimHomeProviderId` y `FWUpgradeToolEM061KGL.exe -f ...` falla en `CMbnWinRtHelper::ChangeUsbMode` (`GetDeviceService`, incluido `-m 6` QDLOADER `11 00 00 00`); módem intacto |
| 12 de diciembre de 2026, manual V1.0 y adaptador USB (F22) | Manual oficial `Hardware Design V1.0` (73 págs.) confirma cero pines EDL/UART en M.2; prueba física del módulo fuera del ThinkPad en adaptador M.2 Key B → USB con USIM lista reproduce exactamente `2c7c:6008` truncado, `low-power` y error 47, demostrando que el bloqueo reside en la NVM del módulo |

La secuencia exacta entre todos los textos del 30 de agosto no está
acreditada por logs independientes dentro del árbol. Conservar la
discrepancia del reset descrita abajo.

## Catálogo de resultados y decisión

| Prueba / transporte | Resultado documentado | Decisión aplicable al mismo estado |
|---|---|---|
| `qmi_wwan` alta genérica sin DTR | WDM/net creados, transacciones expiran | Resolver el tratamiento DTR, no declarar conectividad |
| Alta con referencia `0121` o DTR manual | QMI Sync/modelo responden | Diagnóstico QMI recuperado, no conversión MBIM |
| DMS Get Model | `EM061K-GL` | Prueba útil de transporte |
| DMS Get Operating Mode | `low-power`, `HW restricted: no` | Separar estado de radio de restricción física informada |
| DMS online/offline/reset | `UnknownError (47)` | No repetir bajo la misma hipótesis; causa no demostrada sólo por el código |
| FCC DMS estándar | `WmsInvalidMessageId (57)` | Mensaje rechazado/no disponible en esa implementación |
| DMS Get Supported Messages | `NotSupported (94)` | No inferir que todo DMS esté ausente |
| DMS UIM antiguo | `NotSupported (94)` | Usar UIM moderno si la consulta SIM se necesita |
| UIM moderno y verificación PIN2 correcta | SIM legible, PIN2 verificado; radio siguió low-power | No usar PIN2/FDN como reparación de composición |
| CTL Get Version Info MI_00 | Timeout en unas sesiones; éxito en otras notas | No usarlo como prueba única |
| CTL Get Version Info MI_02 | 28 servicios | Segundo QMUX, no AT |
| DMS online por MI_02 una vez | Error 47; siguió low-power | Otro transporte no evitó la restricción |
| QMI ATR | `InvalidServiceType (31)` | No hay AT Relay exportado |
| GAS USB Composition | `InvalidServiceType (31)` | No hay GAS exportado |
| Sierra USB Composition | `WmsInvalidMessageId (57)` | No aplicar extensión de otro fabricante |
| QMI AT `0x08` Get Supported Messages | `InvalidQmiCommand (71)` | ATCoP no acredita ejecución AT arbitraria |
| AT directo MI_02 | Sin respuesta | No es canal AT |
| `option` sobre MI_00 | ttyUSB creado, cero bytes a AT/ATI | Nodo aparente; no repetir para fabricar AT |
| MBIM por WDM QMI / MI_02 | Timeout/EPIPE, sin OPEN_DONE | No enviar comandos de servicio sin apertura |
| Primer MBIM_OPEN MI_02 sin ModemManager | EPIPE/timeout, sin AT | Carrera con esos clientes descartada en el ensayo |
| Primer MBIM_OPEN MI_00 tras corte selectivo | EPIPE, sin AT | Interfaz original tampoco recuperó MBIM |
| QCDM VERSION_INFO por WDM o MI_00 | Ninguna respuesta | No se identificó QCDM |
| QCDM VERSION_INFO por MI_02 | Respuesta QMUX | Confirmó clasificación QMUX |
| QCDM EDL por WDM, control MI_00 y MI_02 | Un envío por transporte, siguió `2c7c:6008` | No hay entrada EDL por esas vías |
| DMS Get Boot Image Download `0x004F` | Error 57 | No enviar Set `0x0050` tras consulta rechazada |
| DMS Set Firmware ID `0x003E` | Un envío, error 57, sin EDL | Ruta boot-and-hold rechazada |
| Reserva CTL de `0xE3` y `0xE4` por MI_00 y MI_02 | Error 31 | Servicios internos no exportados; no inventar cliente |
| Servicios externos `0x30/31/36/44/4D` | Sin ruta AT/EFS/composición encontrada | No probar escrituras especulativas |
| BIOS WWAN deshabilitada | USB desaparece | Evidencia de control de presencia/alimentación |
| BIOS WWAN reactivada, arranque aislado | Mismo fallo MBIM | Corte no borra NVM usbnet |
| Ciclo/reset hub USB | Reenumeración, sin MBIM | No equivale a reset físico total del módem |
| EC WFWU, secuencia OEM y 0x88 durante 10 s | USB no desapareció por EC; sin MBIM | No repetir ni habilitar ec_sys por esta hipótesis |
| QSwitch MBIM+GPS / All Port | `0x80070032`, GetDeviceService falla | Driver/VM no crean el Device Service ausente |
| SMBIOS Lenovo temporal en VM | No cambió resultado; anulaciones retiradas en F06 y validadas bajo EFI en F21 (`VerifyPlatform pass`) | SMBIOS/CPUID descartados definitivamente como causa del bloqueo |
| Servicios Windows `DPRService` / `MAService` / `QService` (F21) | DPR es SAR sin perfil `21SE`; MAService sale por `isFccMode=false`; QService cicla 150× en `GetSimHomeProviderId` | Servicios OEM Windows no recuperan RmNet/`low-power` |
| `FWUpgradeToolEM061KGL.exe -f` y `-m 1..6` (F21) | `CMbnWinRtHelper::ChangeUsbMode` lanza `exception other` en `GetDeviceService` (`{6427015F-...}`) | Sin Device Service MBIM no se entrega ni siquiera `-m 6` QDLOADER (`11 00 00 00`) |
| Aislamiento físico en adaptador externo M.2 Key B → USB con USIM (F22) | Idéntico `2c7c:6008` truncado (sin interfaz 1), `01.015`, `low-power`, error 47, USIM `ready`, NAS `Radio interfaces: 1` por proxy QMI | Descartados ThinkPad, BIOS, EC, ranura M.2 y SIM: el bloqueo vive en la NVM del módulo |
| Borrador de soporte a terceros (F24) | Archivado sin enviar por directiva expresa del 17/11/2026 | Vía descartada; trabajar sólo con capacidades técnicas propias/locales |
| DMS restore factory defaults | F01/F02 dicen aceptado, espera alimentación; F02 dice que no restauró MBIM | Vía cerrada para ese incidente; discrepancia histórica explícita |
| Flasheo `_01.017` | Auditado con firmas GPG/PKCS#7 (F20) y planificado en 5 fases (F19), no ejecutado | No afirmar éxito, copia de NAND o resultado MBIM |

F10 preserva la sonda QCDM: petición `7e 00 78 f0 7e`, CRC reflejado con
polinomio `0x8408`, inicial `0xFFFF`, complemento final, desescape `0x7d` XOR
`0x20` y delimitador `0x7e`. Exigía respuesta completa de VERSION_INFO, CRC
correcto y carga de al menos 55 bytes; una respuesta que empieza `0x01` era
QMUX. F11 preserva la trama EDL de un solo envío. No confundir ambas sondas.

## Registro de diferencias y resolución operativa

| Diferencia | Fuentes y tratamiento |
|---|---|
| «No se hizo reset» frente a reset ejecutado | F04/F06 niegan ejecución; F01/F02 describen la orden y F02 el arranque posterior. Conservar el resultado específico descrito y la discrepancia; no negar la ejecución ni proponer repetirla. |
| Rescate automático instalado frente a sistema limpio | F01/F06 registran instalación; F07/F04 limpieza; F02 ofrece otra variante opcional. Identificar unidades por nombre y comprobar el sistema actual. |
| Helper Lenovo instalado, vacío o pendiente | Estado de distintas sesiones; inspeccionar los binarios reales, nunca asumir instalación por una frase archivada. |
| new_id «sin quirk» frente a herencia DTR | La omisión se refiere al alta genérica. La forma con vendor/product de referencia copia driver_info en el kernel probado. |
| GPS sin bulk frente a segundo transporte | No hay puerto serie bulk; sí QMUX por control CDC. Ambas observaciones pueden coexistir. |
| Error 47 «es FCC» frente a hipótesis EFS | Conservar el rechazo como observado y la causa como inferencia mientras falte lectura directa. |
| `/dev/smd8` en el prototipo | El análisis posterior identifica `/dev/at_mdm0`. El servicio `0xE4` sigue sin exportarse; cambiar el nombre no valida el prototipo. |
| Flasheo como garantía frente a hipótesis | El XML propietario puede restaurar configuración, pero no demuestra usbnet=2. No se ejecutó el flasheo. |
| rawdata tratado como intervalo | Los atributos propietarios no declaran sector size; no reinterpretar como borrado NAND físico. |
| F09 primero «no se ha enviado EDL», después envíos | Son fases sucesivas dentro de un mismo registro, no dos estados finales incompatibles. |
| Títulos «por hacer» de F07 con resultados ya escritos | Usar el resultado posterior de cada tarea; la lista de abiertos se reconstruye, no se copia literalmente. |
| Debian sin Windows frente a pruebas Windows previas | Preferencia de aquella investigación, no una prohibición general de la skill. |
| Autorización y excepción de batería | F09 registra permiso específico y continuación sin cargador con batería descargándose. No trasladarlo a sesiones nuevas ni exigir otra aprobación si ya hay una autorización actual suficiente. |

## Intento operativo de agosto: qué ocurrió

F09 registró root, kernel `6.12.101`, batería descargándose y AC=0.
Se suspendió el avance destructivo y después se continuó por instrucción
expresa sin conectar el cargador. Se instaló qdl 1.0 de Debian, se verificaron CAB y
payload, se preparó XML de lectura NAND y se dejó qdl esperando EDL.

Los clientes se detuvieron para las sondas, MI_00 se liberó y se restauró.
Después de cada transición fallida qdl siguió en `Waiting for EDL device` y
se terminó con SIGINT. No hubo Sahara/programador/NAND. ModemManager se
restauró y volvió a reconocer la unidad. Los números de batería, espacio
libre y ruta temporal completos se conservan en F09 como datos de sesión.

## Qué sigue abierto

Las pruebas de diciembre de 2026 cerraron las dos grandes incógnitas por
software y aislamiento: ni la pila completa de servicios/actualizador OEM en
Windows 11 con SMBIOS Lenovo validado (F21) logra entregar el cambio de modo
(`GetDeviceService` falla por ausencia del servicio Quectel en RmNet), ni el
portátil ThinkPad interviene en el fallo, pues el módulo extraído en un
adaptador M.2 Key B → USB externo con USIM operativa (F22) reproduce exactamente
la composición truncada y el rechazo `UnknownError (47)`. El manual oficial
`Hardware Design V1.0` (73 páginas) confirma además que el conector M.2 de 75
pines no expone ningún contacto `USB_BOOT`/EDL ni UART AT TX/RX.

Por tanto, sólo queda una frontera física o un hallazgo estático nuevo sobre el
encaminamiento QMI del baseband: acceso físico verificado a EDL (`05c6:9008` o
`2c7c:9008`) o UART/DIAG sobre pads internos con esquema fiable (los pads de las
fotos FCC carecen de serigrafía; no puentear a ciegas ni aplicar pull-up a `DPR`
pin 25 o `USIM_DET` pin 66 con el módulo apagado), o programación física de
NAND. No basta un adaptador M.2–USB genérico.

Si aparece esa capacidad, validar identidad, acceso y respuestas antes de
cualquier cambio. La ruta menos amplia para restaurar composición sería
consultar/cambiar/releer usbnet por AT real y después verificar MBIM; un
reflasheo completo tiene condiciones y resultado menos específicos. Las
referencias de [MBIM](mbim-sim-fcc-datos.md) y [firmware](firmware-sahara-firehose.md)
definen cada recorrido.

No se puede deducir de estos archivos un test point, operación QMI no publicada
o parche de firmware que resuelva el transporte. Una futura prueba debe
aportar evidencia nueva, registrar una hipótesis delimitada, separar lecturas
de escrituras y restaurar su estado temporal.
