#!/usr/bin/env python3
"""Diagnostico de red de una sola corrida. Windows y Linux, solo Python 3.8+.
Solo lee y mide: no cambia nada. Guarda un reporte .txt en la carpeta actual.

  python diagnostico_red.py
  python diagnostico_red.py --servicio app.cliente.com --puerto 443
"""
import argparse, html, json, os, shutil, platform, random, re, socket, statistics, struct
import subprocess, threading, time, urllib.request
from collections import Counter
from datetime import datetime

WIN = platform.system() == "Windows"
reporte = []


def say(txt=""):
    print(txt, flush=True)
    reporte.append(txt)


def run(cmd, limite=25):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                           timeout=limite, env=dict(os.environ, LC_ALL="C"))
        return p.returncode, p.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def ruta():
    """(IP del router, interfaz usada)."""
    if WIN:
        _, out = run(["route", "print", "-4", "0.0.0.0"])
        m = re.search(r"^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+([\d.]+)\s+([\d.]+)", out, re.M)
        return (m.group(1), m.group(2)) if m else (None, None)
    _, out = run(["ip", "route"])
    m = re.search(r"default via (\S+) dev (\S+)", out)
    return (m.group(1), m.group(2)) if m else (None, None)


def ping(host):
    cmd = ["ping", "-n", "1", "-w", "1500", host] if WIN else ["ping", "-c", "1", "-W", "2", host]
    code, out = run(cmd)
    if code != 0 or (WIN and "TTL=" not in out.upper()):
        return None
    m = re.search(r"(?:time|tiempo)[=<]\s*([\d.]+)", out)
    return float(m.group(1)) if m else None


def serie(nombre, host, n):
    muestras = []
    for _ in range(n):
        muestras.append(ping(host))
        time.sleep(0.2)
    ok = [x for x in muestras if x is not None]
    r = {"perdida": 100 * (n - len(ok)) / n, "prom": None, "max": None, "jitter": None}
    if ok:
        r["prom"] = statistics.mean(ok)
        r["max"] = max(ok)
        r["jitter"] = statistics.mean([abs(a - b) for a, b in zip(ok, ok[1:])]) if len(ok) > 1 else 0
        say(f"  {nombre:<10} perdida {r['perdida']:.0f}% | prom {r['prom']:.0f} ms | "
            f"max {r['max']:.0f} ms | jitter {r['jitter']:.0f} ms")
    else:
        say(f"  {nombre:<10} sin respuesta")
    return r


def wifi(iface):
    """Muestra datos del Wi-Fi y devuelve True si la senal es debil."""
    debil = False
    if WIN:
        _, out = run(["netsh", "wlan", "show", "interfaces"])
        m = re.search(r"(?:Signal|Se.{1,2}al)\s*:\s*(\d+)%", out)
        if not m:
            say("  Sin datos de Wi-Fi (vas por cable, o Windows pide activar Ubicacion)")
            return False
        for linea in out.splitlines():
            if re.search(r"SSID|Signal|Se.{1,2}al|Channel|Canal|Radio|Band|rate|velocidad", linea, re.I) \
                    and "BSSID" not in linea:
                say("  " + linea.strip())
        debil = int(m.group(1)) < 50
        _, redes = run(["netsh", "wlan", "show", "networks", "mode=bssid"])
        canales = re.findall(r"^\s*(?:Channel|Canal)\s*:\s*(\d+)", redes, re.M)
    else:
        _, link = run(["iw", "dev", iface or "wlan0", "link"])
        if "signal" not in link:
            say(f"  {iface} no es Wi-Fi conectado (cable, o falta el paquete iw)")
            return False
        for linea in link.splitlines():
            if re.search(r"SSID|freq|signal|bitrate", linea):
                say("  " + linea.strip())
        m = re.search(r"signal:\s*(-?\d+)", link)
        debil = bool(m) and int(m.group(1)) < -70
        _, redes = run(["nmcli", "-t", "-f", "CHAN", "dev", "wifi", "list"])
        canales = re.findall(r"^(\d+)$", redes, re.M)
    if canales:
        say("  Redes visibles por canal: " +
            ", ".join(f"canal {c}: {n}" for c, n in sorted(Counter(canales).items(), key=lambda x: int(x[0]))))
    return debil


def consulta_dns(servidor):
    """ms de una consulta sin cache (nombre al azar) directo a ese servidor."""
    nombre = f"t{random.randrange(10**9)}.example.com"
    paquete = struct.pack(">HHHHHH", random.randrange(65535), 0x0100, 1, 0, 0, 0)
    paquete += b"".join(bytes([len(p)]) + p.encode() for p in nombre.split(".")) + b"\0\0\1\0\1"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(2)
        t = time.time()
        try:
            s.sendto(paquete, (servidor, 53))
            s.recvfrom(1024)
        except OSError:
            return None
        return (time.time() - t) * 1000


def dns_sistema():
    try:
        socket.getaddrinfo("google.com", 443)
        return True
    except OSError:
        return False


def servicio(host, puerto, n=20):
    tiempos = []
    for _ in range(n):
        t = time.time()
        try:
            with socket.create_connection((host, puerto), timeout=4):
                tiempos.append((time.time() - t) * 1000)
        except OSError:
            pass
        time.sleep(0.5)
    prom = f"{statistics.mean(tiempos):.0f} ms" if tiempos else "-"
    say(f"  {host}:{puerto} -> {len(tiempos)}/{n} conexiones, prom {prom}")
    return n - len(tiempos)


def velocidad():
    """Descarga ~10 s y mide el ping mientras la linea esta ocupada."""
    pings, fin = [], threading.Event()

    def medir():
        while not fin.is_set():
            x = ping("1.1.1.1")
            if x is not None:
                pings.append(x)
            time.sleep(0.3)

    hilo = threading.Thread(target=medir, daemon=True)
    hilo.start()
    total, inicio = 0, time.time()
    try:
        while time.time() - inicio < 10:
            req = urllib.request.Request("https://speed.cloudflare.com/__down?bytes=20000000",
                                         headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                while time.time() - inicio < 10:
                    bloque = resp.read(65536)
                    if not bloque:
                        break
                    total += len(bloque)
    except OSError as e:
        say(f"  La descarga fallo: {e}")
    segundos = time.time() - inicio
    fin.set()
    hilo.join(timeout=5)
    if total:
        say(f"  Descarga aprox: {total * 8 / segundos / 1e6:.1f} Mbps (una sola conexion)")
    carga = statistics.median(pings) if total and pings else None
    if carga:
        say(f"  Ping con la linea ocupada: {carga:.0f} ms")
    return carga


def recorrido_saltos():
    """Salto por salto hasta internet: muestra donde empieza la perdida o la demora."""
    if WIN:
        cmd = ["tracert", "-d", "-h", "8", "-w", "1000", "1.1.1.1"]
    elif shutil.which("mtr"):
        cmd = ["mtr", "-n", "-r", "-c", "20", "1.1.1.1"]
    else:
        cmd = ["tracepath", "-n", "-m", "8", "1.1.1.1"]
    _, out = run(cmd, 60)
    for linea in out.splitlines():
        if linea.strip():
            say("  " + linea.rstrip())
    if not out.strip():
        say("  No disponible (en Linux instala mtr)")


def errores_interfaz(iface):
    cmd = ["netstat", "-e"] if WIN else ["ip", "-s", "link", "show", iface or "wlan0"]
    _, out = run(cmd)
    for linea in out.splitlines():
        if linea.strip():
            say("  " + linea.rstrip())


def librespeed():
    """Usa librespeed-cli si esta instalado (opcional). Devuelve dict o None."""
    exe = shutil.which("librespeed-cli")
    if not exe:
        say("  (Para medir tambien la subida, instala librespeed-cli)")
        return None
    _, out = run([exe, "--json"], 90)
    try:
        d = json.loads(out)
        d = d[0] if isinstance(d, list) else d
        say(f"  librespeed: bajada {d['download']} Mbps | subida {d['upload']} Mbps | ping {d['ping']} ms")
        return d
    except (ValueError, KeyError, IndexError, TypeError):
        say("  librespeed-cli no devolvio un resultado")
        return None


def guardar_html(archivo, hallazgos):
    lista = "".join(f"<li>{html.escape(h)}</li>" for h in hallazgos)
    detalle = html.escape("\n".join(reporte))
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("<!doctype html><meta charset='utf-8'><title>Diagnostico de red</title>"
                "<style>body{font-family:sans-serif;max-width:800px;margin:2em auto;padding:0 1em}"
                "pre{background:#f4f4f4;padding:1em;overflow:auto}</style>"
                f"<h1>Diagnostico de red</h1><h2>Hallazgos</h2><ul>{lista}</ul>"
                f"<h2>Detalle de las pruebas</h2><pre>{detalle}</pre>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--servicio", help="dominio o IP de la automatizacion")
    ap.add_argument("--puerto", type=int, default=443)
    ap.add_argument("--paquetes", type=int, default=60)
    a = ap.parse_args()
    if a.servicio is None:
        a.servicio = input("Dominio o IP del servicio (Enter para omitir): ").strip()

    gw, iface = ruta()
    say(f"DIAGNOSTICO DE RED - {datetime.now():%Y-%m-%d %H:%M}")
    say(f"Sistema: {platform.system()} | Router: {gw} | Interfaz: {iface}")
    if not gw:
        say("No hay ruta a ningun router: revisa que estes conectado.")

    say("\n[1] Wi-Fi")
    debil = wifi(iface)

    say("\n[2] Ping (tarda un poco)")
    r = serie("Router", gw, a.paquetes) if gw else None
    i_net = serie("Internet", "1.1.1.1", a.paquetes)

    say("\n[3] DNS")
    resuelve = dns_sistema()
    say(f"  DNS del equipo: {'funciona' if resuelve else 'NO RESUELVE'}")
    for nombre, ip in (("Router", gw), ("Cloudflare", "1.1.1.1"), ("Google", "8.8.8.8")):
        if ip:
            ms = consulta_dns(ip)
            say(f"  {nombre:<10} " + (f"{ms:.0f} ms" if ms is not None else "sin respuesta"))

    fallos = 0
    if a.servicio:
        say("\n[4] Servicio")
        fallos = servicio(a.servicio, a.puerto)

    say("\n[5] Velocidad y latencia bajo carga")
    carga = velocidad()
    ls = librespeed()

    say("\n[6] Ruta hasta internet")
    recorrido_saltos()

    say("\n[7] Contadores de la interfaz (errores / descartados)")
    errores_interfaz(iface)

    say("\n=== POR DONDE ATACAR ===")
    hallazgos = []
    router_ping = r is not None and r["prom"] is not None
    local_mal = router_ping and (r["perdida"] > 2 or r["prom"] > 20 or r["jitter"] > 15)
    internet_mal = i_net["perdida"] > 2 or (i_net["jitter"] or 0) > 30
    if debil:
        hallazgos.append("Senal Wi-Fi debil: acercar el router, poner un access point o usar cable.")
    if local_mal:
        hallazgos.append("Falla entre este equipo y el router: revisar Wi-Fi, canal, cable o el router.")
    if i_net["prom"] is None:
        hallazgos.append("Internet no responde al ping: linea caida, proveedor o ping bloqueado.")
    elif internet_mal and not local_mal:
        hallazgos.append("Router bien pero internet inestable: apunta al modem o al proveedor.")
    if not resuelve:
        hallazgos.append("El DNS no resuelve: probar 1.1.1.1 y 8.8.8.8.")
    if fallos:
        hallazgos.append("Fallo la conexion al servicio: comparar con datos del telefono. "
                         "Si falla tambien ahi, revisar el servidor.")
    if carga and i_net["prom"] and carga - i_net["prom"] > 100:
        hallazgos.append("La latencia sube mucho con la linea ocupada (bufferbloat): "
                         "revisar quien consume o activar SQM/QoS.")
    if not hallazgos:
        hallazgos.append("No se vio ninguna falla en ESTA corrida. Si es intermitente, no queda "
                         "descartada: revisar registros del router y repetir a la hora que falla.")
    for h in hallazgos:
        say("- " + h)

    base = f"diagnostico_{datetime.now():%Y%m%d_%H%M%S}"
    with open(base + ".txt", "w", encoding="utf-8") as f:
        f.write("\n".join(reporte))
    guardar_html(base + ".html", hallazgos)
    datos = {
        "Router perdida %": r and r["perdida"], "Router ping ms": r and r["prom"],
        "Internet perdida %": i_net["perdida"], "Internet ping ms": i_net["prom"],
        "Internet jitter ms": i_net["jitter"], "Fallos al servicio": fallos,
        "Ping bajo carga ms": carga,
        "Bajada Mbps": ls and ls.get("download"), "Subida Mbps": ls and ls.get("upload"),
    }
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(datos, f)
    print(f"\nReporte guardado: {base}.txt y {base}.html")


if __name__ == "__main__":
    main()
