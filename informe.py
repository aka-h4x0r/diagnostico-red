"""Genera el reporte HTML (autocontenido: funciona sin internet)."""
import html
from datetime import datetime

E = html.escape
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{background:#0e1110;color:#e9efec;font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif;padding:24px;
 -webkit-print-color-adjust:exact;print-color-adjust:exact}
main{max-width:980px;margin:auto;display:grid;gap:18px}
header,section{border-radius:18px;padding:28px;background:#1b201e;break-inside:avoid}
header{background:radial-gradient(circle at 85% 0,#1f9d63,#0b3b27 45%,#07150f)}
h1{font-size:clamp(30px,6vw,52px);line-height:1.05;letter-spacing:-1px}
h1 span,h2 span{color:#6dffab}
h2{font-size:23px;margin-bottom:16px}
.marca{font-weight:700;margin-bottom:34px;color:#6dffab}
.muted{color:#a9b8b0;font-size:13px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.card{background:#242b28;border-radius:14px;padding:16px;border-top:4px solid #55605a}
.card b{display:block;font-size:28px;margin:4px 0}
.ok{border-color:#6dffab}.ok em{color:#6dffab}.mal{border-color:#ff7a6b}.mal em{color:#ff7a6b}
em{font-style:normal;font-weight:700;font-size:13px}
ol{padding-left:20px}li{margin:8px 0}
.dos{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}
svg{width:100%;height:auto;display:block}
text{fill:#a9b8b0;font-size:12px}
.barra{display:grid;grid-template-columns:110px 1fr 70px;gap:10px;align-items:center;margin:10px 0}
.barra i{display:block;height:14px;border-radius:8px;background:linear-gradient(90deg,#0f6b43,#6dffab)}
table{width:100%;border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #333c38;text-align:left}
th{color:#6dffab}
pre{overflow:auto;font-size:12px;color:#a9b8b0;white-space:pre-wrap}
"""


def num(v, unidad=""):
    return "-" if v is None else f"{v:.0f}{unidad}"


def lineas(series):
    """Grafica de latencia; los puntos rojos son paquetes perdidos."""
    valores = [x for s in series.values() for x in s if x is not None]
    if not valores:
        return "<p class='muted'>Sin respuestas de ping.</p>"
    tope = max(valores) * 1.15 or 1
    w, h, izq = 900, 230, 50
    out = [f"<svg viewBox='0 0 {w} {h}'>"]
    for f in (0, .5, 1):
        y = 200 - f * 185
        out.append(f"<line x1='{izq}' x2='{w}' y1='{y}' y2='{y}' stroke='#333c38'/>"
                   f"<text x='0' y='{y + 4}'>{tope * f:.0f} ms</text>")
    for k, (nombre, s) in enumerate(series.items()):
        color = ("#6dffab", "#e9efec")[k % 2]
        paso = (w - izq - 5) / max(len(s) - 1, 1)
        tramo = []
        for n, v in enumerate(s + [None]):
            if v is None:
                if tramo:
                    out.append(f"<polyline fill='none' stroke='{color}' stroke-width='2' points='{' '.join(tramo)}'/>")
                tramo = []
                if n < len(s):
                    out.append(f"<circle cx='{izq + n * paso:.1f}' cy='{12 + k * 10}' r='4' fill='#ff7a6b'/>")
            else:
                tramo.append(f"{izq + n * paso:.1f},{200 - v / tope * 185:.1f}")
        out.append(f"<rect x='{izq + k * 130}' y='215' width='14' height='4' fill='{color}'/>"
                   f"<text x='{izq + k * 130 + 20}' y='221'>{E(nombre)}</text>")
    return "".join(out) + "</svg>"


def barras(datos, unidad):
    validos = [v for _, v in datos if v is not None]
    if not validos:
        return "<p class='muted'>Sin datos en esta corrida.</p>"
    tope = max(validos) or 1
    return "".join(
        f"<div class='barra'><span>{E(n)}</span><span><i style='width:{0 if v is None else max(v / tope * 100, 2):.0f}%'></i></span>"
        f"<span>{num(v, unidad)}</span></div>" for n, v in datos)


def generar(archivo, g, hallazgos, detalle, marca):
    tarjetas = "".join(
        f"<div class='card {clase}'>{E(titulo)}<b>{E(valor)}</b>"
        f"<em>{ {'ok': 'Bien', 'mal': 'Revisar'}.get(clase, 'Sin dato' if valor == '-' else 'Medido') }</em></div>"
        for titulo, valor, clase in g.get("tarjetas", []))
    canales = sorted(g.get("canales", {}).items(), key=lambda x: int(x[0]))
    equipos = g.get("equipos")
    bloque_equipos = ""
    if equipos:
        filas = "".join(f"<tr><td>{E(ip)}</td><td>{E(mac)}</td><td>{E(extra)}</td></tr>" for ip, mac, extra in equipos)
        bloque_equipos = (f"<section><h2>Equipos <span>en la red</span></h2><table>"
                          f"<tr><th>IP</th><th>MAC</th><th>Fabricante / nota</th></tr>{filas}</table></section>")
    doc = f"""<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Diagnóstico de red</title>
<style>{CSS}</style><main>
<header><div class="marca">{E(marca)}</div><h1>Diagnóstico<br><span>de red</span></h1>
<p class="muted">{datetime.now():%d/%m/%Y %H:%M}</p></header>
<section><h2>Resumen <span>rápido</span></h2><div class="cards">{tarjetas}</div></section>
<section><h2>Por dónde <span>atacar</span></h2><ol>{''.join(f'<li>{E(h)}</li>' for h in hallazgos)}</ol></section>
<section><h2>Latencia <span>paquete por paquete</span></h2>{lineas(g.get('series', {}))}
<p class="muted">Los puntos rojos (arriba) son paquetes sin respuesta.</p></section>
<div class="dos"><section><h2>Consulta <span>DNS</span></h2>{barras(list(g.get('dns', {}).items()), ' ms')}</section>
<section><h2>Redes por <span>canal</span></h2>{barras([('Canal ' + c, n) for c, n in canales], '')}</section></div>
{bloque_equipos}
<section><h2>Detalle <span>técnico</span></h2><pre>{E(chr(10).join(detalle))}</pre></section>
<p class="muted">Foto de un momento: una corrida sin fallas no descarta un problema intermitente.</p></main></html>"""
    with open(archivo, "w", encoding="utf-8") as f:
        f.write(doc)
