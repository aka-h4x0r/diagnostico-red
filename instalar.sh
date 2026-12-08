#!/usr/bin/env bash
# Instala lo que necesitan los scripts en Arch, Debian/Ubuntu o Fedora.
set -e
if command -v pacman >/dev/null; then
  sudo pacman -S --needed python iputils iproute2 iw mtr arp-scan gping
elif command -v apt-get >/dev/null; then
  sudo apt-get update && sudo apt-get install -y python3 iputils-ping iproute2 iw mtr-tiny arp-scan
elif command -v dnf >/dev/null; then
  sudo dnf install -y python3 iputils iproute iw mtr arp-scan gping
else
  echo "Distro no reconocida: instala python3, ping, ip e iw a mano."; exit 1
fi
echo "Listo. Corre: ./correr.sh"
