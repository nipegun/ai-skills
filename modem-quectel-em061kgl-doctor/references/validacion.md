# Validación de la integración

Fecha de integración inicial: 17 de noviembre de 2026. Ampliación y
anonimización integral: 13 de diciembre de 2026.

## Comprobaciones realizadas

- `quick_validate.py` de `skill-creator`: estructura y frontmatter válidos.
- `python3 -B -m unittest discover -s tests -p 'test_*.py' -v`: **22 pruebas
  correctas**, sin acceso al módem.
- Análisis AST de las cuatro herramientas Python nuevas: correcto.
- `scripts/verificar_integracion.py --proyecto RUTA`: hashes, intervalos,
  símbolos, referencias y estado de cada origen comprobados antes y después
  de cada retirada.

La matriz contiene **455 unidades**, **12.501 líneas originales** (`F01–F41`,
41 archivos) y **704 líneas** de la propuesta e inventario iniciales (`A01–A02`):
**13.205 líneas** y **127 símbolos Python** preservados en total. Las copias
mantienen todas sus líneas; se sustituyen credenciales, rutas de usuario,
perfiles de operadora, nombres de VM, kernels personalizados, hashes/tamaños
privados, marcas horarias/telemetría de sesión y directivas personales por
marcadores genéricos, omitiendo el `sha256` original sin censurar en toda fuente
anonimizada.

## Qué se ha ejercitado

Las pruebas usan sysfs sintético para distinguir MBIM/RmNet con el mismo PID,
relacionar cada WDM y red con su unidad, tratar varias unidades y no divulgar
identificadores ni inferir radio online. Un candidato `05c6:9008` no se da por
identificado como la EM061K.

El rescate se ejercita con un backend simulado: orden unbind/DTR/bind,
restauración con y sin driver previo, ID existente, rechazo de errores
distintos de EEXIST, interrupción y cambio de identidad durante la operación.
No instala persistencia ni promete respuesta QMI por haber enviado DTR.

La auditoría compara un plan XML sintético construido con los datos extraídos
de F08, sus totales, la conservación de rawdata propietario, rechazos de
programaciones incoherentes, patch, archivos ajenos, entidades y escapes del
directorio, y detección de un hash alterado.

La comprobación de cobertura detecta deliberadamente un hueco de la matriz,
una fuente alterada, una referencia operativa perdida y una credencial literal
reintroducida. Estos fallos se inyectan en copias temporales aisladas.

## Límites de esta validación

No se han enviado órdenes USB/QMI/MBIM/QCDM, cambiado servicios o
controladores del anfitrión ni modificado SIM, EC o firmware. Los CAB y
payloads originales no estaban presentes para repetir sus verificaciones de
firma o probar el auditor con el XML binario original.

Las herramientas nuevas quedan verificadas offline; su funcionamiento en el
hardware y las afirmaciones históricas del corpus no se han vuelto a medir.
La validación formal de una skill tampoco demuestra por sí sola que un modelo
resolverá todos los casos: las referencias exigen consultar contexto y
evidencia antes de operaciones específicas.
