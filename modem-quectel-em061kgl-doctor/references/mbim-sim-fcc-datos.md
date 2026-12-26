# MBIM, SIM, FCC/DPR y datos

## Escoger el objetivo y comprobar el canal

Fuentes: F02, F04, F06 y F07; ver [índice](indice-y-evidencias.md).
F06 describe una conexión MBIM que sí funcionó antes del cambio a RmNet.
No mezclar ese incidente de PIN2/FDN con el posterior problema de composición.

| Ajuste documentado de `AT+QCFG="usbnet"` | Composición |
|---:|---|
| 0 | RmNet, normalmente QMI en esta variante |
| 1 | ECM |
| 2 | MBIM |
| 3 | RNDIS |

El ajuste se guarda en NVM. El mismo PID `2c7c:6008` se observó con MBIM y
RmNet. En otras variantes puede cambiar el PID; volver a identificar los
descriptores, driver y nodo de la misma unidad.

Para MBIM se esperan control `02/0e`, datos `0a` y `cdc_mbim`. Antes de
enviar AT encapsulado exigir `MBIM_OPEN`/consulta de capacidades válidos en el
WDM seleccionado. No usar `mbimcli` sobre un WDM que sólo responde a QMI.

## Restaurar `usbnet=2` cuando existe AT real

Un canal AT puede ser UART físico, serie USB funcional o MBIM propietario.
No se deduce de que exista un `ttyUSB`. En el caso RmNet documentado no quedó
un canal AT publicado. El cambio original se hizo por MBIM/QDU desde Debian;
al persistir `0` desapareció precisamente el transporte que lo permitía.

Con el canal validado y autorización vigente para cambiar composición:

1. Consultar `AT+QCFG="usbnet"` y guardar su respuesta sin secretos.
2. Exigir respuesta AT completa, `OK` y valor exacto. Si ya es `2`, no escribir.
   Si no es `0`, no aplicar automáticamente una receta diseñada para `0→2`.
3. Si es exactamente `0`, enviar una vez `AT+QCFG="usbnet",2`.
4. Exigir `OK`, volver a consultar y obtener exactamente `2`.
5. Sólo entonces usar `AT+CFUN=1,1` o el reinicio documentado del módulo.
6. Seguir la reenumeración de la misma unidad y comprobar MBIM real.

Si falta `OK`, la lectura es ambigua o el transporte desaparece antes de
confirmar la escritura, registrar el estado y detenerse; no reiniciar ni
repetir a ciegas.

### Device Service AT reconstruido

```text
UUID canónica: 6427015F-579D-48F5-8C54-F43ED1E76F83
Bytes MBIM:    5f0127649d57f5488c54f43ed1e76f83
CID:           8
Carga:         00 00 00 00 + orden AT en ASCII
Destino local: /dev/at_mdm0
```

La representación de bytes procede del servicio analizado; no convertir una
UUID con una convención de endian distinta sin contrastarla. F12 y F13
preservan la construcción de MBIM_OPEN, COMMAND y CLOSE. Sus pruebas de
apertura temprana fallaron antes de ejecutar la consulta AT. No se ofrece un
helper nuevo que escriba MBIM en la composición RmNet ya descartada.

## SIM y FDN en una composición MBIM funcional

Aplicar sólo cuando el objetivo incluya resolver un bloqueo de SIM o FDN.
No modificar la SIM para recuperar composición USB. Los valores privados de
PIN/PUK/PIN2/PUK2 se proporcionan en la sesión; no están incluidos en la skill.

Seleccionar módem y WDM de esa unidad, consultar `mmcli -m INDICE` y:

```text
mbimcli -p -d NODO_MBIM --query-pin-state
```

El caso previo informó `pin2`, `locked`, tres intentos, `sim-pin2` y
`fixed-dialing`. Verificar intentos actuales; un valor correcto histórico no
autoriza adivinar ni reutilizar el PIN de otra SIM. Tres PIN2 incorrectos
agotaban el contador del caso y obligaban a PUK2.

Secuencia histórica efectiva, con la credencial real en una variable de
entrada oculta y sin registrar la petición/eco que la contiene:

```text
mbimcli -p -d NODO_MBIM --enter-pin="pin2,${PIN2_SIM}"
mbimcli -p -d NODO_MBIM --quectel-set-command="at,AT+CLCK=\"FD\",0,\"${PIN2_SIM}\""
mbimcli -p -d NODO_MBIM --quectel-set-command='at,AT+CLCK="FD",2'
unset PIN2_SIM
```

Recibir la variable por una lectura oculta (`read -rsp` en Bash), nunca como
literal en archivos, historial, capturas ni resultados. Las herramientas CLI
pueden exponer argumentos a otros procesos autorizados; evitar trazas y no
imprimir el eco del comando que contiene la credencial.

La verificación debe terminar en `+CLCK: 0` y `OK`. Desactivar FDN modifica la
SIM y sólo procede con ese objetivo. Deshabilitar permanentemente PIN2 devolvió
`NoDeviceSupport`; no era necesario una vez resuelto FDN. Deshabilitar PIN1
era una elección opcional (`--disable-pin="pin1,..."`), no un paso de rescate.
`mmcli --command` tampoco estaba disponible sin modo de depuración.

### Consulta UIM en RmNet/QMI

Las operaciones antiguas `--dms-uim-get-pin-status` y
`--dms-uim-verify-pin` devolvieron `NotSupported (94)`. Si realmente se
necesita inspeccionar SIM por QMI, usar UIM moderno con el puerto y acceso
exclusivo/proxy coordinados:

```text
qmicli -d NODO_QMI --device-open-qmi --uim-get-card-status
qmicli -d NODO_QMI --device-open-qmi --uim-verify-pin="PIN2,${PIN2_SIM},session-type=primary-gw-provisioning"
```

La segunda orden es una verificación de credencial, no una lectura pasiva.
F06 registró PIN1 desactivado, PIN2 `enabled-not-verified`, tres intentos PIN2,
diez PUK2 y después `enabled-verified`. Una verificación correcta no consumió
intentos, pero fue temporal y no resolvió `low-power`/error 47. No repetirla
como remedio de composición o radio.

## Radio y FCC/DPR Lenovo

En MBIM previamente funcional se envió `AT+CFUN=1` y se obtuvo `OK`. Después
ModemManager informó `on`, `connected`, paquetes `attached` y hubo tráfico.
Eso no acredita que la misma orden llegue desde la composición RmNet actual.

El caso RmNet informó `HW restricted: no`; NetworkManager mostraba WWAN HW y
SW habilitadas y `rfkill` no publicaba bloqueo WWAN. DMS rechazó online,
offline y reset con `UnknownError (47)`. El rechazo es un hecho; la atribución
exclusiva a FCC/DPR no queda demostrada sólo por ese código. El historial
incluye indicios de configuración persistente EFS.

### Helper oficial de Lenovo

El repositorio inspeccionado fue `lenovo/lenovo-wwan-unlock`, commit
`2d0bc9e8b2b80a75ac7f122440f9bca9db22f98c`, 9 de junio de 2026. Contemplaba
L14 Gen 6 + EM061K, kernel al menos 6.5 y ModemManager al menos 1.22, y
describía habilitación para SIM no estadounidenses. Son condiciones de esa
revisión, no una comprobación actual ni permiso para eludir políticas.

Para `2c7c:6008` se invocaba `/opt/fcc_lenovo/DPR_Fcc_unlock_service`, que
consultaba autorización Lenovo SMBIOS y cargaba `libmbimtools.so`. Buscaba
MBIM por `/dev/wwan0mbim0` o un WDM MBIM; no tenía una rama equivalente para
QMI RmNet. En esa composición quedó esperando que MBIM estuviera listo.

El instalador revisado sólo copiaba archivos en Ubuntu/Fedora; en Debian
decía `No need to copy files`. Antes de adaptar una instalación, inspeccionar
versión, rutas reales de ModemManager, librerías y helper. El antiguo
`/usr/libexec/fcc-unlock/Quectel_EM061KGL` era un archivo ajeno a paquetes de
14 bytes con `404: Not Found`; no tratarlo como binario válido.

Operación reconstruida, disponible sólo si el transporte existe:

```text
MBIM UUID: 11223344-5566-7788-99AA-BBCCDDEEFF11
CID: 1        SET: 01 00 00 00
Traducción interna: QMI 0xE3 (Quectel Common v6.1), mensaje 0x003F
TLV activar: 01 01 00 01       TLV consultar: 01 01 00 02
```

CTL rechazó reservar `0xE3` por MI_00 y MI_02 con error 31. No inventar un
CID ni transmitir el mensaje por un servicio distinto. El helper sólo puede
actuar después de recuperar MBIM, no crearlo.

### Hipótesis de EFS `Thin_UI`

El análisis encontró `AT+QCFG="fcc_enable"`,
`quec_comm_qmi_rf_on_req` y la ruta:

```text
/nv/item_files/Thin_UI/enable_thin_ui_cfg
AT+QNVFR="/nv/item_files/Thin_UI/enable_thin_ui_cfg"
AT+QNVFW="/nv/item_files/Thin_UI/enable_thin_ui_cfg",01
```

La relación `00`→bajo consumo/CFUN=4 y `01`→online se documentó mediante
casos equivalentes y análisis, no leyendo ese archivo de la unidad afectada.
La escritura es una reparación propuesta, pendiente de canal AT real y de
aplicabilidad confirmada: leer primero y estudiar una escritura separada sólo
si devuelve exactamente `00`. No asumir que ambas reparaciones (`usbnet` y
EFS) deban ejecutarse juntas. Conservar la respuesta y verificar cada objetivo.

## Registro, perfil y datos

Restaurar o reiniciar ModemManager según el estado guardado y esperar el sondeo
con un límite. Elegir sólo el perfil correspondiente a la SIM instalada;
`<PERFIL_GSM_1>`/`<PERFIL_GSM_2>` son ejemplos históricos, no perfiles que la skill deba crear.
Obtener APN de la configuración aplicable, sin fijar el del artículo Telit.

Comprobar por separado:

1. Radio encendida y sin bloqueo pertinente.
2. Registro y servicio de paquetes asociado.
3. Bearer conectado con IP, rutas y DNS correctos.
4. Tráfico usando la interfaz real; F06 comprobó respuestas a
   `ping -I wwan0 8.8.8.8` en el incidente MBIM anterior.

El ejemplo Techship de Telit FN980 describe raw-IP, interfaz QMAP virtual,
WDA/WDS, APN, direcciones y rutas. Sirve como referencia conceptual para una
futura conexión RmNet cuando exista radio operativa. No copiar
`ep-iface-number=2`, composición o APN de Telit; no hay una receta de llamada
EM061K comprobada en estos archivos para superar el bloqueo actual.

## Criterios de éxito según el objetivo

Para recuperar MBIM: lectura AT exacta `usbnet=2`, reinicio, control/datos
MBIM publicados, asociación automática `cdc_mbim` sin override, nodos de la
unidad y consulta MBIM válida. ModemManager debe reconocerla por MBIM.

Para recuperar servicio móvil, añadir FCC/DPR si se requiere, radio on,
registro, bearer y tráfico. GPS/NMEA se valida sólo por la interfaz final
realmente publicada y cuando forme parte del objetivo; la etiqueta histórica
«GPS» no acredita NMEA. No declarar resueltas todas las fases por haber
creado un `wwanX`.
