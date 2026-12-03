#!/bin/bash
# Restaura la base de datos al estado de hace N minutos (Point-In-Time Recovery).
# Crea una instancia NUEVA (huellaverde-db-restaurada); la original no se toca.
# Uso: ./scripts/restaurar_punto_en_el_tiempo.sh 15
set -euo pipefail
MIN=${1:-15}
HORA=$(date -u -d "-$MIN minutes" +%Y-%m-%dT%H:%M:%SZ)
SUBNETS=$(aws rds describe-db-instances --db-instance-identifier huellaverde-db --query 'DBInstances[0].DBSubnetGroup.DBSubnetGroupName' --output text)
SG=$(aws rds describe-db-instances --db-instance-identifier huellaverde-db --query 'DBInstances[0].VpcSecurityGroups[0].VpcSecurityGroupId' --output text)
echo "Restaurando huellaverde-db al estado de $HORA…"
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier huellaverde-db \
  --target-db-instance-identifier huellaverde-db-restaurada \
  --restore-time "$HORA" --db-subnet-group-name "$SUBNETS" --vpc-security-group-ids "$SG" \
  --db-instance-class db.t3.micro --no-publicly-accessible >/dev/null
aws rds wait db-instance-available --db-instance-identifier huellaverde-db-restaurada
aws rds describe-db-instances --db-instance-identifier huellaverde-db-restaurada --query 'DBInstances[0].Endpoint.Address' --output text
echo "Listo. Para usarla, actualiza el stack o cambia DATABASE_URL al nuevo endpoint."
