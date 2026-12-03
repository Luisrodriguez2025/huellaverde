#!/bin/bash
# Demostración de balanceo: muestra qué servidor (y en qué zona) atiende cada petición.
# Uso: ./scripts/ver_balanceo.sh https://www.tudominio.xyz
URL=${1:?"Uso: $0 https://tu-sitio"}
for i in $(seq 1 12); do
  curl -s -o /dev/null -D - "$URL/health/?n=$i" | grep -i "x-served-by" | tr -d '\r'
  sleep 0.5
done
