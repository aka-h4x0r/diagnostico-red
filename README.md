# diagnostico-red

Herramientas para encontrar por donde falla una red: Wi-Fi, router, proveedor, DNS o servicio.
Solo miden; no cambian ninguna configuracion. Usalas en redes propias o con permiso.

## Linux (Arch, Debian/Ubuntu, Fedora)

```bash
git clone https://github.com/TU_USUARIO/diagnostico-red.git
cd diagnostico-red
./instalar.sh
./correr.sh
```

## Windows

```bat
git clone https://github.com/TU_USUARIO/diagnostico-red.git
cd diagnostico-red
instalar.bat
correr.bat
```

Sin git: boton **Code > Download ZIP** y doble clic en `instalar.bat` y `correr.bat`.

## Uso

`correr.sh` / `correr.bat` abren un menu:

1. Diagnostico completo (reporte .txt y .html para el cliente)
2. Recorrido de senal por puntos del lugar
3. Monitor de caidas (Ctrl+C para el resumen)
4. Comparar antes / despues
5. Diagnostico + equipos en la red (con permiso; en Linux usa [arp-scan](https://github.com/royhills/arp-scan) y detecta IP repetidas)

Directo, sin menu: `python diagnostico_red.py --servicio dominio.com --puerto 443`

Los reportes quedan en `reportes/` y no se suben al repositorio, porque tienen datos de la red revisada.
En Linux, el conteo de redes por canal requiere NetworkManager.

## Herramientas opcionales que complementan

- [librespeed-cli](https://github.com/librespeed/speedtest-cli): si esta instalado, el diagnostico mide bajada y subida.
  En Arch esta en AUR (`librespeed-cli-bin`).
- [trippy](https://github.com/fujiapple852/trippy): ruta en vivo, salto por salto (`winget install trippy` en Windows).
- [wifi-heatmapper](https://github.com/hnykda/wifi-heatmapper): mapa de calor del Wi-Fi sobre un plano.

Ver [GUIA.md](GUIA.md) para entender que puede fallar y como usar el prompt.
