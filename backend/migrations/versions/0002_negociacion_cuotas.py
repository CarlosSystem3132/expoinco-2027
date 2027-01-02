"""Cuotas pactadas en la negociación: monto de la primera cuota y fecha del saldo.

Petición del propietario: al iniciar una negociación con pago en 2 cuotas se registran
el monto de la primera cuota y la fecha comprometida de la segunda cuota o saldo.

Revision ID: 0002_negociacion_cuotas
Revises: 0001_esquema_inicial
"""
import sqlalchemy as sa
from alembic import op

revision = "0002_negociacion_cuotas"
down_revision = "0001_esquema_inicial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("operacion") as lote:
        lote.add_column(sa.Column("monto_primera_cuota", sa.Numeric(12, 2), nullable=True))
        lote.add_column(sa.Column("fecha_compromiso_saldo", sa.Date(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("operacion") as lote:
        lote.drop_column("fecha_compromiso_saldo")
        lote.drop_column("monto_primera_cuota")
