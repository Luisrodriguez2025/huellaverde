#!/bin/bash
# Respaldo manual de la base de datos y copia a otra región (recuperación ante desastres).
# Ejecutar en AWS CloudShell o con AWS CLI configurado.
set -euo pipefail
REGION=us-east-1
REGION_DR=us-west-2
FECHA=$(date +%Y%m%d-%H%M)
SNAP=huellaverde-manual-$FECHA

echo "1) Creando snapshot $SNAP en $REGION…"
aws rds create-db-snapshot --region $REGION --db-instance-identifier huellaverde-db --db-snapshot-identifier $SNAP >/dev/null
aws rds wait db-snapshot-available --region $REGION --db-snapshot-identifier $SNAP
echo "   listo."

ARN=$(aws rds describe-db-snapshots --region $REGION --db-snapshot-identifier $SNAP --query 'DBSnapshots[0].DBSnapshotArn' --output text)
KMS=$(aws kms describe-key --region $REGION_DR --key-id alias/aws/rds --query KeyMetadata.Arn --output text)
echo "2) Copiando el snapshot a $REGION_DR (región de contingencia)…"
aws rds copy-db-snapshot --region $REGION_DR --source-region $REGION \
  --source-db-snapshot-identifier "$ARN" --target-db-snapshot-identifier "$SNAP-dr" --kms-key-id "$KMS" >/dev/null
echo "   copia iniciada: $SNAP-dr (puede tardar unos minutos)."
