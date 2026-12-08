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

- Revision rapida: `correr.sh --servicio dominio.com --puerto 443` (o `correr.bat`).
- Registrar caidas por horas: `python monitor_red.py --servicio dominio.com` (Ctrl+C para el resumen).

Los reportes quedan en `reportes/` y no se suben al repositorio, porque tienen datos de la red revisada.
En Linux, el conteo de redes por canal requiere NetworkManager.
