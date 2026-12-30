"""Esquema inicial completo de docs/04.

Crea todas las tablas y, sobre todo, los índices únicos parciales que garantizan que
ningún stand se comprometa dos veces (RNF-01) y que no haya empresas duplicadas (RF-50).

Revision ID: 0001_esquema_inicial
Revises:
"""
from alembic import op

from app.models import Base

revision = "0001_esquema_inicial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # El esquema completo se crea a partir de los modelos, que son la transcripción de docs/04.
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
