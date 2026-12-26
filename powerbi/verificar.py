"""Comprueba las medidas DAX: las vuelve a calcular con pandas desde los mismos CSV y compara.

  py -X utf8 verificar.py consultas     escribe consultas.json, con el DAX que se corre en el modelo abierto en Power BI Desktop
  py -X utf8 verificar.py comparar      compara resultados_dax.json con pandas

No usa el código del modelo: cada cifra se calcula aparte, desde los datos."""
import json, pathlib, sys
import pandas as pd
A = pathlib.Path(__file__).resolve().parent
CAL, CAN, LIN, TIP = {'Calendario[Mes número]': 'm'}, {'Canal[Canal]': 'canal'}, {"'Línea'[Línea]": 'linea_id'}, {'Producto[Tipo]': 'tipo'}
VENTA = ['Venta', 'Unidades', 'Costo', 'Utilidad', 'Margen %', 'Precio promedio', 'Costo promedio', 'Productos vendidos', 'Venta AA', 'Unidades AA', 'Utilidad AA', 'Margen AA %', 'Precio AA', 'Variación', 'Variación %', 'Variación unidades %', 'Variación precio %', 'Cambio de margen',
         'Presupuesto', 'Presupuesto a la fecha', 'Cumplimiento %', 'Brecha', 'Presupuesto por venir', 'Proyección de cierre', 'Falta para la meta', 'Efecto precio', 'Efecto volumen', 'Nuevos o retirados', 'Control de efectos', 'Venta perdida', 'Venta perdida %']
INV = ['Unidades en inventario', 'Inventario a costo', 'Meses de cobertura', 'Días sin inventario', 'Días sin inventario %', 'Disponibilidad %', 'Productos con quiebre']
COM = ['Órdenes', 'Valor comprado', 'Valor recibido', 'Valor por llegar', 'Órdenes recibidas', 'A tiempo %', 'Días de entrega', 'Días de retraso']
CLI = ['Venta a clientes', 'Clientes activos', 'Venta por cliente', 'Venta a clientes AA', 'Variación clientes %', 'Concentración 10 %']
TIE = ['Venta en tiendas', 'Compras en tienda', 'Valor por compra', 'Venta en tiendas AA', 'Variación tiendas %']
RES = ['Visitas', 'Pedidos web', 'Conversión %', 'Visitas desde celular %', 'Casos', 'Casos por falta de producto %', 'Horas a la primera respuesta', 'Calificación', 'Gastos', 'Gastos AA', 'Variación gastos %', 'Gasto sobre venta %', 'Utilidad operativa', 'Margen operativo %', 'Venta de equilibrio']
SEN = ['Centro', 'Salto promedio', 'Meses comparados', 'Meses con señal']
CORTES = [('año', {}, VENTA + INV + COM + CLI + TIE + RES), ('mes', CAL, VENTA + INV + COM + CLI + TIE + RES), ('canal', CAN, VENTA), ('línea', LIN, VENTA + INV + COM), ('tipo', TIP, VENTA + INV + COM), ('línea y canal', {**LIN, **CAN}, VENTA), ('canal y mes', {**CAN, **CAL}, VENTA),
          ('proveedor', {'Proveedor[Proveedor id]': 'proveedor_id'}, COM), ('tipo de cliente', {'Cliente[Tipo de cliente]': 'tipo_cliente'}, CLI), ('ciudad', {'Cliente[Ciudad]': 'ciudad'}, CLI), ('tienda', {'Tienda[Tienda]': 'tienda'}, TIE)]
def consultas():
    q = {n: 'EVALUATE SUMMARIZECOLUMNS ( ' + ', '.join(['Calendario[Año]', *c] + [f'"{m}", [{m}]' for m in M]) + ' )' for n, c, M in CORTES}
    q['clase'] = 'EVALUATE SUMMARIZECOLUMNS ( Calendario[Año], Producto[Producto], TREATAS ( { 2026 }, Calendario[Año] ), "v", [Venta], "c", [Clase] )'
    q['segmento'] = 'EVALUATE SUMMARIZECOLUMNS ( Calendario[Año], Cliente[Cliente], TREATAS ( { 2026 }, Calendario[Año] ), "s", [Segmento] )'
    q['comparación'] = "EVALUATE SUMMARIZECOLUMNS ( Calendario[Año], 'Comparación'[Comparación], \"v\", [Venta], \"m\", [Margen %] )"
    q['señales'] = 'EVALUATE ADDCOLUMNS ( VALUES ( Canal[Canal] ), ' + ', '.join(f'"{m}", [{m}]' for m in SEN) + ' )'
    (A / 'consultas.json').write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding='utf-8')

def lee(n, *f): return pd.read_csv(A / 'datos' / f'{n}.csv', parse_dates=list(f or ['fecha']) if f != (None,) else None)
P, C = lee('productos', None), lee('canales', None)
V, B, I = lee('ventas').merge(P, on='producto_id').merge(C, on='canal_id'), lee('presupuesto').merge(C, on='canal_id'), lee('inventario').merge(P, on='producto_id')
O = lee('compras', 'fecha_pedido', 'fecha_prometida', 'fecha_llegada').merge(P, on='producto_id'); O['valor'] = O.unidades * O.costo_unitario
K = lee('ventas_cliente').merge(lee('clientes', None).rename(columns={'tipo': 'tipo_cliente'}), on='cliente_id'); T, W, S, G = lee('ventas_tienda'), lee('web'), lee('servicio'), lee('gastos')
for t in (V, B, I, K, T, W, S, G): t['a'], t['m'] = t.fecha.dt.year, t.fecha.dt.month
FIN = V.fecha.max(); FINMES = FIN + pd.offsets.MonthEnd(0)
def div(a, b): return None if a is None or b is None or b == 0 else a / b
def menos(a, b): return None if b is None else (a or 0) - b
def suma(d, c): return d[c].sum() if len(d) else None

def esperado(a, f, M):
    def fil(t, omite=()):
        for c, v in f.items():
            if c not in omite: t = t[t[c] == v]
        return t
    def par(t):   # el año pedido y el anterior; el anterior, solo hasta el último mes con datos si el año va incompleto
        x, y = t[t.a == a], t[t.a == a - 1]; return fil(x), fil(y[y.m <= FIN.month] if a == FIN.year else y)
    r = {}
    if 'Venta' in M:
        v, y = par(V); ven, uni, cos, vaa, uaa, caa = (suma(d, c) for d in (v, y) for c in ('venta', 'unidades', 'costo')); ut, uta = menos(ven, cos), menos(vaa, caa)
        r.update({'Venta': ven, 'Unidades': uni, 'Costo': cos, 'Utilidad': ut, 'Margen %': div(ut, ven), 'Precio promedio': div(ven, uni), 'Costo promedio': div(cos, uni), 'Productos vendidos': v[v.unidades > 0].producto_id.nunique() or None, 'Venta AA': vaa, 'Unidades AA': uaa, 'Utilidad AA': uta, 'Margen AA %': div(uta, vaa), 'Precio AA': div(vaa, uaa)})
        r['Variación'] = menos(ven, vaa); r['Variación %'] = div(r['Variación'], vaa); r['Variación unidades %'] = div(menos(uni, uaa), uaa); r['Variación precio %'] = div(menos(r['Precio promedio'], r['Precio AA']), r['Precio AA']) if uni else None
        r['Cambio de margen'] = None if r['Margen AA %'] is None else ((r['Margen %'] or 0) - r['Margen AA %']) * 100
        b = fil(B[B.a == a], ('tipo',)) if 'tipo' not in f else None; b = B[B.a == a] if b is None else b; pre, pf = suma(b, 'presupuesto'), suma(b[b.fecha <= FIN], 'presupuesto'); cum = None if 'tipo' in f else div(ven, pf)
        r.update({'Presupuesto': pre, 'Presupuesto a la fecha': pf, 'Cumplimiento %': cum, 'Brecha': None if cum is None else ven - pf, 'Presupuesto por venir': None if pre is None else pre - (pf or 0), 'Proyección de cierre': None if cum is None else ven + (pre - pf) * cum, 'Falta para la meta': None if cum is None else max(pre - ven, 0)})
        g = lambda d: d.groupby('producto_id')[['venta', 'unidades']].sum(); x = g(v).join(g(y), how='outer', rsuffix='_y').fillna(0); dos = x[(x.unidades > 0) & (x.unidades_y > 0)]; uno = x[(x.unidades > 0) != (x.unidades_y > 0)]; p0 = dos.venta_y / dos.unidades_y
        r['Efecto precio'] = (dos.venta - dos.unidades * p0).sum(); r['Efecto volumen'] = ((dos.unidades - dos.unidades_y) * p0).sum(); r['Nuevos o retirados'] = None if vaa is None else (uno.venta - uno.venta_y).sum(); r['Control de efectos'] = 0
        r['Venta perdida'] = suma(v, 'venta_perdida'); r['Venta perdida %'] = div(r['Venta perdida'], (ven or 0) + (r['Venta perdida'] or 0))
    if 'Días sin inventario' in M:
        i = fil(I[I.a == a]); d = suma(i, 'dias_sin_inventario'); r['Días sin inventario'] = d; r['Días sin inventario %'] = z = div(d, i.fecha.dt.days_in_month.sum()); r['Disponibilidad %'] = None if z is None else 1 - z; r['Productos con quiebre'] = int((i.groupby('producto_id').dias_sin_inventario.sum() > 0).sum()) or None
        if len(i):
            u = i.fecha.max(); c = fil(V[(V.fecha <= u) & (V.fecha > u - pd.DateOffset(months=3))], ('m',)).costo.sum(); r['Unidades en inventario'], r['Inventario a costo'] = (i[i.fecha == u][k].sum() for k in ('inventario_final', 'valor_a_costo')); r['Meses de cobertura'] = div(r['Inventario a costo'], c / 3)
    if 'Órdenes' in M:
        def o_(col):
            t = O[O[col].dt.year == a]; t = t[t[col].dt.month == f['m']] if 'm' in f else t; return fil(t, ('m',))
        o = o_('fecha_pedido'); l = o[o.fecha_llegada.notna()]; t = l[l.fecha_llegada > l.fecha_prometida]
        r.update({'Órdenes': len(o) or None, 'Valor comprado': suma(o, 'valor'), 'Valor recibido': suma(o_('fecha_llegada'), 'valor'), 'Valor por llegar': suma(o[o.fecha_llegada.isna()], 'valor'), 'Órdenes recibidas': len(l) or None, 'A tiempo %': div(int((l.fecha_llegada <= l.fecha_prometida).sum()), len(l)),
            'Días de entrega': (l.fecha_llegada - l.fecha_pedido).dt.days.mean() if len(l) else None, 'Días de retraso': (t.fecha_llegada - t.fecha_prometida).dt.days.mean() if len(t) else None})
    if 'Venta a clientes' in M:
        v, y = par(K); x, z = suma(v, 'venta'), suma(y, 'venta'); n = v[v.venta > 0].cliente_id.nunique() or None
        r.update({'Venta a clientes': x, 'Clientes activos': n, 'Venta por cliente': div(x, n), 'Venta a clientes AA': z, 'Variación clientes %': div(menos(x, z), z), 'Concentración 10 %': div(v.groupby('cliente_id').venta.sum().nlargest(10).sum(), x)})
    if 'Venta en tiendas' in M:
        v, y = par(T); x, z, n = suma(v, 'venta'), suma(y, 'venta'), suma(v, 'compras'); r.update({'Venta en tiendas': x, 'Compras en tienda': n, 'Valor por compra': div(x, n), 'Venta en tiendas AA': z, 'Variación tiendas %': div(menos(x, z), z)})
    if 'Visitas' in M:
        w, s, (g, ga) = fil(W[W.a == a]), fil(S[S.a == a]), par(G); vi, pe, ca, ga_, gt = suma(w, 'visitas'), suma(w, 'pedidos'), suma(s, 'casos'), suma(ga, 'valor'), suma(g, 'valor'); uo = None if gt is None else r['Utilidad'] - gt
        r.update({'Visitas': vi, 'Pedidos web': pe, 'Conversión %': div(pe, vi), 'Visitas desde celular %': div(suma(w, 'visitas_celular'), vi), 'Casos': ca, 'Casos por falta de producto %': div(suma(s, 'casos_por_falta'), ca), 'Horas a la primera respuesta': div((s.casos * s.horas_respuesta).sum(), ca), 'Calificación': div((s.casos * s.calificacion).sum(), ca),
            'Gastos': gt, 'Gastos AA': ga_, 'Variación gastos %': div(menos(gt, ga_), ga_), 'Gasto sobre venta %': div(gt, r['Venta']), 'Utilidad operativa': uo, 'Margen operativo %': div(uo, r['Venta']), 'Venta de equilibrio': div(gt, r['Margen %'])})
    return r

def comparar():
    R = json.loads((A / 'resultados_dax.json').read_text(encoding='utf-8')); n = mal = 0; medidas = set()
    def ve(donde, x, y):
        nonlocal n, mal; n += 1; x = None if isinstance(x, dict) else x
        bien = (x or '') == (y or '') if isinstance(x, str) or isinstance(y, str) else abs(float(x or 0) - float(y or 0)) <= 1e-9 * max(1, abs(float(y or 0)))
        if not bien:
            mal += 1
            if mal <= 15: print('DIFERENTE', donde, '| DAX', x, '| pandas', y)
    for k, c, M in CORTES:
        assert 'error' not in R[k], (k, R[k]); llaves = list(c.values())
        for fila in R[k]['filas']:
            if fila[0] is None: continue   # órdenes que llegan fuera del calendario o no han llegado
            f = dict(zip(llaves, fila[1:1 + len(c)])); e = esperado(fila[0], f, M)
            for m, x in zip(M, fila[1 + len(c):]): medidas.add(m); ve((k, fila[0], f, m), x, e.get(m))
    v = V[V.a == 2026].groupby('producto').venta.sum(); v = v[v > 0]; ac = v.map(lambda z: v[v >= z].sum() / v.sum()); cl = ac.map(lambda z: 'A' if z <= .8 else 'B' if z <= .95 else 'C')
    for _, p, x, c in R['clase']['filas']: ve(('clase', p), c, cl.get(p))
    def seg(d):
        u = d[d.venta > 0].fecha.max(); q = (FIN.year - u.year) * 12 + FIN.month - u.month; h = d[d.a == 2026].venta.sum(); z = d[(d.a == 2025) & (d.m <= FIN.month)]
        return 'Dejó de comprar' if q > 6 else 'En riesgo' if q >= 3 else 'Nuevo' if not len(z) else 'Creciendo' if h >= z.venta.sum() else 'Bajando'
    sg = K.groupby('cliente').apply(seg)
    for _, p, s in R['segmento']['filas']: ve(('segmento', p), s, sg.get(p))
    for a, comp, x, m in R['comparación']['filas']:
        if a is None: continue
        h, y, y0 = V[V.a == a], V[V.a == a - 1], V[(V.a == a - 1) & ((V.m <= FIN.month) | (a < FIN.year))]; u12 = V[(V.fecha > min(FIN, pd.Timestamp(a, 12, 1)) - pd.DateOffset(months=12)) & (V.fecha <= pd.Timestamp(a, 12, 1))]; s = lambda d: d.venta.sum(); g = lambda d: 1 - d.costo.sum() / d.venta.sum() if len(d) else None
        E = {'Actual': (s(h), g(h)), 'Año anterior': (s(y0), g(y0)), 'Acumulado': (s(h), g(h)), 'Acumulado año anterior': (s(y0), g(y0)), 'Últimos 12 meses': (s(u12), g(u12))}
        cam = (s(h) - s(y0), g(h) - g(y0)) if len(y0) else (None, None); E['Cambio'] = cam; E['Cambio %'] = E['Cambio del acumulado %'] = (cam[0] / s(y0), cam[1] / g(y0)) if len(y0) else (None, None)
        ve(('comparación', a, comp, 'Venta'), x, E[comp][0]); ve(('comparación', a, comp, 'Margen %'), m, E[comp][1])
    for fila in R['señales']['filas']:
        t = V[V.canal == fila[0]].groupby('fecha').venta.sum(); c = (t / t.shift(12) - 1).dropna(); mr = c.diff().abs().mean(); e = [None, mr, len(c), int(((c > c.mean() + 2.66 * mr) | (c < c.mean() - 2.66 * mr)).sum())]; e[0] = c.mean()
        for m, x, y in zip(SEN, fila[1:], e): medidas.add(m); ve(('señales', fila[0], m), x, y)
    print(f'{n} comparaciones de {len(medidas)} medidas, {mal} diferencias'); return mal
if __name__ == '__main__':
    if sys.argv[1:] == ['consultas']: consultas()
    else: sys.exit(1 if comparar() else 0)
