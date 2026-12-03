#!/bin/bash
# Genera los valores secretos para los parámetros de CloudFormation.
# Guárdalos en un lugar seguro (NO los subas a GitHub).
gen() { LC_ALL=C tr -dc 'A-Za-z0-9' < /dev/urandom | head -c "$1"; echo; }
echo "DjangoSecretKey : $(gen 50)"
echo "DBPassword      : $(gen 20)"
echo "OriginSecret    : $(gen 32)"
