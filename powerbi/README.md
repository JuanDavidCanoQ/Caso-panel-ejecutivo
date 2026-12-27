# Modelo de Power BI · Andarela

**Español** · [English](#english)

Un modelo semántico y tres informes de Power BI, guardados como texto (formato PBIP: TMDL y PBIR). Andarela es una empresa ficticia y **todos los datos son sintéticos**.

| Informe | Preguntas que responde |
|---|---|
| `Direccion-comercial.pbip` | ¿Cómo va el año? ¿Cambió por precio o por volumen? ¿Es ruido o cambió de verdad? ¿Qué pasa si cambio el precio? |
| `Inventario-y-compras.pbip` | ¿Hay producto para sostener la venta? ¿Qué productos hacen la venta? ¿Quién entrega a tiempo? |
| `Clientes-y-tiendas.pbip` | ¿A quién hay que llamar? ¿Qué tienda crece? ¿Las visitas se vuelven pedidos? |

## Abrirlo
1. Descarga el repositorio (botón **Code → Download ZIP**) y descomprímelo.
2. Abre cualquiera de los tres archivos `.pbip` con Power BI Desktop.
3. Pulsa **Actualizar**. Los datos se leen de este mismo repositorio; si pide credenciales, elige **Anónimo**. Para usar la copia local, cambia el parámetro `Carpeta` por la ruta de `powerbi\datos\`, terminada en `\`.

Los informes vienen en tema oscuro. Las imágenes claras de la página son los mismos informes con otros colores.

## Qué hay adentro
| Carpeta | Contenido |
|---|---|
| `Andarela.SemanticModel/` | El modelo: 26 tablas, 20 relaciones, 127 medidas con descripción, 2 roles y un grupo de cálculo |
| `*.Report/` | Las páginas y los objetos de cada informe |
| `datos/` | 15 tablas en CSV, inventadas |
| `verificar.py` | Vuelve a calcular las medidas con pandas y las compara con el modelo |
| `verificacion.json` | Resultado de la última comparación |

## Decisiones del modelo
- **Estrella.** Cada tabla de hechos se conecta solo con las dimensiones que la explican. Línea filtra también desde Producto, porque el presupuesto se define por línea.
- **Precio y volumen por producto.** Los dos efectos se calculan producto por producto y luego se suman. Lo que entró o salió del catálogo va aparte.
- **Mismos meses.** El año en curso se compara solo con los meses que ya tienen datos en el anterior.
- **Señales.** Los límites salen de un gráfico de control XmR: promedio ± 2,66 veces el salto promedio entre meses.
- **Venta perdida.** Unidades que faltaron por no tener producto, valoradas al precio de venta del mes.
- **Escenario de precio.** Usa una elasticidad constante que elige quien lee. Es un supuesto, no una estimación.

## Comprobación
`verificar.py consultas` escribe las consultas DAX; se corren en el modelo abierto y el resultado se guarda en `resultados_dax.json`. `verificar.py comparar` calcula lo mismo desde los CSV. Última comparación: **18.866 valores de 76 medidas, 0 diferencias**.

---

## English

A semantic model and three Power BI reports, saved as text (PBIP format: TMDL and PBIR). Andarela is a fictional company and **all data is synthetic**. The reports are in Spanish. They use a dark theme; the light images on the page show the same reports with different colors.

| Report | Questions it answers |
|---|---|
| `Direccion-comercial.pbip` (sales management) | How is the year going? Did price or volume change it? Is it noise or a real change? What if I change the price? |
| `Inventario-y-compras.pbip` (inventory and purchasing) | Is there stock to sustain sales? Which products make the sales? Who delivers on time? |
| `Clientes-y-tiendas.pbip` (customers and stores) | Whom should we call? Which store is growing? Do visits become orders? |

**To open it:** download the repository, open any `.pbip` file with Power BI Desktop and press **Refresh**. Data is read from this repository; if asked for credentials, choose **Anonymous**. To use the local copy, set the `Carpeta` parameter to the path of `powerbi\datos\`, ending in `\`.

**Design choices:** star schema; price and volume effects computed product by product and then added up; the current year is compared only with the months that already have data; signals use XmR control-chart limits; lost sales are missing units valued at the month's selling price; the price scenario uses a constant elasticity chosen by the reader, which is an assumption.

**Check:** `verificar.py` recalculates the measures with pandas and compares them with the model. Last run: **18,866 values from 76 measures, 0 differences**.

© 2026 Juan David Cano · Todos los derechos reservados · All rights reserved
