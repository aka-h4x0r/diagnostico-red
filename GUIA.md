# Guia de la red: que puede fallar

Camino: **equipo -> Wi-Fi o cable -> router -> modem y proveedor -> internet -> servicio**

| Si falla | Posibles causas | Posible solucion |
|---|---|---|
| Wi-Fi o cable | Senal debil, canal saturado, cable danado | Cambiar canal, acercar o usar cable |
| Router | Se reinicia, se calienta, demasiados equipos | Ventilar, actualizar o cambiarlo |
| Modem o proveedor | Linea inestable | Reportar con horas y capturas |
| DNS | El servidor no responde | Cambiar de DNS |
| Servicio | Servidor caido o lento | Revisar los logs |

## Herramientas que solo observan

- [WiFiAnalyzer](https://github.com/VREMSoftwareDevelopment/WiFiAnalyzer) (Android): canales saturados y fuerza de la senal.
- [gping](https://github.com/orf/gping): ping con grafica a varios destinos. Ejemplo: `gping 192.168.1.1 1.1.1.1`
- [trippy](https://github.com/fujiapple852/trippy): en que salto empieza la demora o la perdida.

## Pedir ayuda con el prompt

Sube `prompt_diagnostico.xml` a un chat con Claude, llena `<datos_de_la_visita>` y adjunta el reporte.
No guardes en el repositorio copias con datos de clientes, y antes de compartir un reporte quita
el nombre del Wi-Fi, las MAC y las direcciones que identifiquen la red.
