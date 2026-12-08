#!/usr/bin/env python3
"""Monitor de caidas de red. Funciona en Windows y Linux, solo con Python 3.

Uso:
  python monitor_red.py --servicio app.cliente.com
  python monitor_red.py --servicio 192.168.1.50 --puerto 1883 --router 192.168.1.1

Detener con Ctrl+C para ver el resumen. Todo queda en un archivo CSV.
"""
import argparse, csv, platform, re, socket, subprocess, time
from collections import Counter
from datetime import datetime

WIN = platform.system() == "Windows"


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=8)
        return p.returncode, p.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def gateway():
    if WIN:
        _, out = run(["route", "print", "-4", "0.0.0.0"])
        m = re.search(r"^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)", out, re.M)
    else:
        _, out = run(["ip", "route"])
        m = re.search(r"default via (\S+)", out)
    return m.group(1) if m else None


def ping(host):
    """Devuelve la latencia en ms, o None si no hubo respuesta."""
    cmd = ["ping", "-n", "1", "-w", "2000", host] if WIN else ["ping", "-c", "1", "-W", "2", host]
    code, out = run(cmd)
    # Windows devuelve 0 aun con "host inaccesible": se exige TTL=
    if code != 0 or (WIN and "TTL=" not in out.upper()):
        return None
    m = re.search(r"(?:time|tiempo)[=<]\s*([\d.]+)", out)
    return float(m.group(1)) if m else 0.0


def tcp(host, port):
    t = time.time()
    try:
        with socket.create_connection((host, port), timeout=4):
            return round((time.time() - t) * 1000, 1)
    except OSError:
        return None


def dns(name):
    try:
        socket.getaddrinfo(name, 443)
        return True
    except OSError:
        return False


def wifi():
    """Senal del Wi-Fi: % en Windows, dBm en Linux. Vacio si va por cable."""
    if WIN:
        _, out = run(["netsh", "wlan", "show", "interfaces"])
        m = re.search(r"(?:Signal|Se.{1,2}al)\s*:\s*(\d+)%", out)
        return m.group(1) + "%" if m else ""
    _, out = run(["iw", "dev"])
    for iface in re.findall(r"Interface (\S+)", out):
        _, link = run(["iw", "dev", iface, "link"])
        m = re.search(r"signal:\s*(-?\d+)", link)
        if m:
            return m.group(1) + "dBm"
    return ""


def diagnostico(router, internet, nombre, servicio):
    if internet is None and router is None:
        return "RED LOCAL (Wi-Fi/cable/router)"
    if internet is None:
        return "PROVEEDOR DE INTERNET o modem"
    if not nombre:
        return "DNS"
    if servicio is False:
        return "SERVICIO (nuestro servidor o el camino hacia el)"
    # si internet responde, un router que ignora el ping no es una caida
    return "OK"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--servicio", help="dominio o IP del sistema de la automatizacion")
    ap.add_argument("--puerto", type=int, default=443)
    ap.add_argument("--router", help="IP del router (se detecta sola)")
    ap.add_argument("--cada", type=float, default=5, help="segundos entre pruebas")
    a = ap.parse_args()

    gw = a.router or gateway()
    if not gw:
        raise SystemExit("No detecte el router. Usa --router 192.168.x.x")

    archivo = f"red_{datetime.now():%Y%m%d_%H%M%S}.csv"
    conteo, total = Counter(), 0
    print(f"Router: {gw} | Registro: {archivo} | Ctrl+C para terminar")

    with open(archivo, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["hora", "router_ms", "internet_ms", "dns_ok", "servicio_ms", "wifi", "diagnostico"])
        try:
            while True:
                hora = f"{datetime.now():%Y-%m-%d %H:%M:%S}"
                r = ping(gw)
                i = ping("1.1.1.1")
                if i is None:
                    i = ping("8.8.8.8")
                n = dns("google.com")
                s = tcp(a.servicio, a.puerto) if a.servicio else None
                estado = None if not a.servicio else s is not None
                d = diagnostico(r, i, n, estado)
                senal = wifi()
                w.writerow([hora, r, i, n, s, senal, d])
                f.flush()
                total += 1
                conteo[d] += 1
                if d != "OK":
                    print(f"{hora}  FALLA: {d}  (wifi {senal or 'n/a'})")
                elif total % 12 == 0:
                    print(f"{hora}  ok  router={r} internet={i} servicio={s} wifi={senal or 'n/a'}")
                time.sleep(a.cada)
        except KeyboardInterrupt:
            pass

    print(f"\nRESUMEN ({total} pruebas)")
    for d, c in conteo.most_common():
        print(f"  {d}: {c} ({100 * c / total:.1f}%)")


if __name__ == "__main__":
    main()
