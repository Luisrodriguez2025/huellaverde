#!/bin/bash
# Ejecutar DENTRO de una instancia (Session Manager) para provocar el autoescalado.
# Sube la CPU al 100 % durante 10 minutos; el grupo de autoescalado agregará servidores.
sudo dnf install -y stress-ng >/dev/null 2>&1
stress-ng --cpu 0 --timeout 600s --metrics-brief
