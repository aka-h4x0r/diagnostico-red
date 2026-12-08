#!/usr/bin/env python3
"""Menu principal. Los reportes se guardan en la carpeta desde donde se ejecuta."""
import csv, glob, json, subprocess, sys
from datetime import datetime
from pathlib import Path

import diagnostico_red as d

AQUI = Path(__file__).resolve().parent


def recorrido():
    """Mide en distintos puntos del lugar para encontrar zonas malas."""
    gw, iface = d.ruta()
    if not gw:
        print("No estas conectado a ninguna red.")
        return
    archivo = f"recorrido_{datetime.now():%Y%m%d_%H%M%S}.csv"
    filas = []
    while True:
        lugar = input("\nNombre del punto (Enter para terminar): ").strip()
        if not lugar:
            break
        d.wifi(iface)
        r = d.serie("Router", gw, 20)
        filas.append([lugar, r["perdida"], r["prom"], r["max"], r["jitter"]])
    if filas:
        with open(archivo, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["punto", "perdida_%", "prom_ms", "max_ms", "jitter_ms"])
            w.writerows(filas)
        peor = max(filas, key=lambda x: (x[1], x[2] or 9999))
        print(f"\nPunto mas flojo: {peor[0]}. Guardado en {archivo}")


def comparar():
    archivos = sorted(glob.glob("diagnostico_*.json"))
    if len(archivos) < 2:
        print("Se necesitan al menos 2 diagnosticos (antes y despues).")
        return
    for n, a in enumerate(archivos, 1):
        print(f"  {n}. {a}")
    try:
        antes = archivos[int(input(f"Numero del ANTES [{len(archivos) - 1}]: ") or len(archivos) - 1) - 1]
        despues = archivos[int(input(f"Numero del DESPUES [{len(archivos)}]: ") or len(archivos)) - 1]
    except (ValueError, IndexError):
        print("Numero no valido.")
        return
    a, b = (json.loads(Path(x).read_text(encoding="utf-8")) for x in (antes, despues))

    def fmt(v):
        return "-" if v is None else f"{v:.1f}" if isinstance(v, float) else str(v)

    print(f"\n{'Medida':<22}{'Antes':>10}{'Despues':>10}")
    for k in a:
        print(f"{k:<22}{fmt(a[k]):>10}{fmt(b.get(k)):>10}")


def main():
    while True:
        print("\n1) Diagnostico completo\n2) Recorrido de senal por puntos"
              "\n3) Monitor de caidas\n4) Comparar antes / despues"
              "\n5) Diagnostico completo + equipos en la red\n0) Salir")
        op = input("Opcion: ").strip()
        if op == "1":
            subprocess.run([sys.executable, str(AQUI / "diagnostico_red.py")])
        elif op == "2":
            recorrido()
        elif op == "3":
            s = input("Dominio o IP del servicio (Enter para omitir): ").strip()
            extra = ["--servicio", s] if s else []
            try:
                subprocess.run([sys.executable, str(AQUI / "monitor_red.py"), *extra])
            except KeyboardInterrupt:
                pass
        elif op == "4":
            comparar()
        elif op == "5":
            if input("Tienes permiso del dueno de la red? (s/n): ").strip().lower() == "s":
                subprocess.run([sys.executable, str(AQUI / "diagnostico_red.py"), "--equipos"])
        elif op == "0":
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
