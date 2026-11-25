"""Esquema inicial de Taxodino (v0.2.0).

Activa pgvector y pg_trgm, y crea las 14 tablas: catÃ¡logos, dinosaurios, usuarios y
recomendaciones (incluidas `modelos` y `recomendaciones`), con Ã­ndices trigram sobre
`dinosaurios.nombre` y `dinosaurios.nombre_cientifico`.

Revision ID: 0001
Revises:
Fecha: 2026-11-24
"""
from collections.abc import Sequence

import pgvector.sqlalchemy
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Extensiones: pgvector (embeddings) y pg_trgm (bÃºsqueda tolerante a errores).
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.create_table('dietas',
    sa.Column('id', sa.SmallInteger(), nullable=False),
    sa.Column('nombre', sa.String(length=40), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_dietas')),
    sa.UniqueConstraint('nombre', name=op.f('uq_dietas_nombre'))
    )
    op.create_table('modelos',
    sa.Column('version', sa.String(length=30), nullable=False),
    sa.Column('fecha_entrenamiento', sa.DateTime(timezone=True), nullable=False),
    sa.Column('metricas', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('activo', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.PrimaryKeyConstraint('version', name=op.f('pk_modelos'))
    )
    op.create_index('uq_modelos_activo', 'modelos', ['activo'], unique=True, postgresql_where=sa.text('activo'))
    op.create_table('paises',
    sa.Column('id', sa.SmallInteger(), nullable=False),
    sa.Column('nombre', sa.String(length=100), nullable=False),
    sa.Column('iso', sa.CHAR(length=2), nullable=False),
    sa.Column('continente', sa.String(length=40), nullable=True),
    sa.Column('lat', sa.Float(), nullable=True),
    sa.Column('lng', sa.Float(), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_paises')),
    sa.UniqueConstraint('iso', name=op.f('uq_paises_iso'))
    )
    op.create_table('periodos',
    sa.Column('id', sa.SmallInteger(), nullable=False),
    sa.Column('nombre', sa.String(length=60), nullable=False),
    sa.Column('inicio_ma', sa.Float(), nullable=True),
    sa.Column('fin_ma', sa.Float(), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_periodos')),
    sa.UniqueConstraint('nombre', name=op.f('uq_periodos_nombre'))
    )
    op.create_table('usuarios',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nombre', sa.String(length=100), nullable=False),
    sa.Column('username', sa.String(length=20), nullable=False),
    sa.Column('email', sa.String(length=254), nullable=False),
    sa.Column('password_hash', sa.String(length=100), nullable=False),
    sa.Column('rol', sa.Enum('usuario', 'admin', name='rol', native_enum=False, create_constraint=True, length=30), server_default='usuario', nullable=False),
    sa.Column('email_verificado', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('es_sintetico', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_usuarios')),
    sa.UniqueConstraint('email', name=op.f('uq_usuarios_email')),
    sa.UniqueConstraint('username', name=op.f('uq_usuarios_username'))
    )
    op.create_table('dinosaurios',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nombre', sa.String(length=150), nullable=False),
    sa.Column('nombre_cientifico', sa.String(length=150), nullable=False),
    sa.Column('grupo', sa.Enum('teropodo', 'ave', 'sauropodomorfo', 'ornitopodo', 'ceratopsio', 'paquicefalosaurio', 'estegosaurio', 'anquilosaurio', 'ornitisquio_basal', name='grupo', native_enum=False, create_constraint=True, length=30), nullable=True),
    sa.Column('periodo_id', sa.SmallInteger(), nullable=True),
    sa.Column('dieta_id', sa.SmallInteger(), nullable=True),
    sa.Column('longitud_m', sa.Float(), nullable=True),
    sa.Column('peso_kg', sa.Float(), nullable=True),
    sa.Column('altura_m', sa.Float(), nullable=True),
    sa.Column('descripcion', sa.Text(), nullable=True),
    sa.Column('fuente_descripcion', sa.Text(), nullable=True),
    sa.Column('wikidata_id', sa.String(length=20), nullable=True),
    sa.Column('pbdb_id', sa.Integer(), nullable=True),
    sa.Column('descubridor', sa.String(length=300), nullable=True),
    sa.Column('anio_descubrimiento', sa.SmallInteger(), nullable=True),
    sa.Column('fuentes', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.Vector(64), nullable=True),
    sa.CheckConstraint('altura_m IS NULL OR altura_m > 0', name=op.f('ck_dinosaurios_altura_positiva')),
    sa.CheckConstraint('longitud_m IS NULL OR longitud_m > 0', name=op.f('ck_dinosaurios_longitud_positiva')),
    sa.CheckConstraint('peso_kg IS NULL OR peso_kg > 0', name=op.f('ck_dinosaurios_peso_positivo')),
    sa.ForeignKeyConstraint(['dieta_id'], ['dietas.id'], name=op.f('fk_dinosaurios_dieta_id_dietas'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['periodo_id'], ['periodos.id'], name=op.f('fk_dinosaurios_periodo_id_periodos'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_dinosaurios')),
    sa.UniqueConstraint('nombre_cientifico', name=op.f('uq_dinosaurios_nombre_cientifico')),
    sa.UniqueConstraint('pbdb_id', name=op.f('uq_dinosaurios_pbdb_id')),
    sa.UniqueConstraint('wikidata_id', name=op.f('uq_dinosaurios_wikidata_id'))
    )
    op.create_index(op.f('ix_dinosaurios_dieta_id'), 'dinosaurios', ['dieta_id'], unique=False)
    op.create_index('ix_dinosaurios_nombre_cientifico_trgm', 'dinosaurios', ['nombre_cientifico'], unique=False, postgresql_using='gin', postgresql_ops={'nombre_cientifico': 'gin_trgm_ops'})
    op.create_index('ix_dinosaurios_nombre_trgm', 'dinosaurios', ['nombre'], unique=False, postgresql_using='gin', postgresql_ops={'nombre': 'gin_trgm_ops'})
    op.create_index(op.f('ix_dinosaurios_periodo_id'), 'dinosaurios', ['periodo_id'], unique=False)
    op.create_table('preferencias_usuario',
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=30), nullable=False),
    sa.Column('valor', sa.String(length=60), nullable=False),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], name=op.f('fk_preferencias_usuario_usuario_id_usuarios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('usuario_id', 'tipo', 'valor', name=op.f('pk_preferencias_usuario'))
    )
    op.create_table('refresh_tokens',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('token_hash', sa.String(length=128), nullable=False),
    sa.Column('expira', sa.DateTime(timezone=True), nullable=False),
    sa.Column('revocado', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], name=op.f('fk_refresh_tokens_usuario_id_usuarios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_refresh_tokens')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_refresh_tokens_token_hash'))
    )
    op.create_index(op.f('ix_refresh_tokens_usuario_id'), 'refresh_tokens', ['usuario_id'], unique=False)
    op.create_table('curiosidades',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('dinosaurio_id', sa.Integer(), nullable=False),
    sa.Column('texto', sa.Text(), nullable=False),
    sa.Column('fuente', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['dinosaurio_id'], ['dinosaurios.id'], name=op.f('fk_curiosidades_dinosaurio_id_dinosaurios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_curiosidades'))
    )
    op.create_index(op.f('ix_curiosidades_dinosaurio_id'), 'curiosidades', ['dinosaurio_id'], unique=False)
    op.create_table('favoritos',
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('dinosaurio_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['dinosaurio_id'], ['dinosaurios.id'], name=op.f('fk_favoritos_dinosaurio_id_dinosaurios'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], name=op.f('fk_favoritos_usuario_id_usuarios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('usuario_id', 'dinosaurio_id', name=op.f('pk_favoritos'))
    )
    op.create_index(op.f('ix_favoritos_dinosaurio_id'), 'favoritos', ['dinosaurio_id'], unique=False)
    op.create_table('imagenes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('dinosaurio_id', sa.Integer(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('miniatura', sa.Text(), nullable=True),
    sa.Column('autor', sa.Text(), nullable=False),
    sa.Column('licencia', sa.String(length=100), nullable=False),
    sa.Column('url_fuente', sa.Text(), nullable=False),
    sa.Column('es_principal', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.ForeignKeyConstraint(['dinosaurio_id'], ['dinosaurios.id'], name=op.f('fk_imagenes_dinosaurio_id_dinosaurios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_imagenes'))
    )
    op.create_index(op.f('ix_imagenes_dinosaurio_id'), 'imagenes', ['dinosaurio_id'], unique=False)
    op.create_index('uq_imagenes_principal', 'imagenes', ['dinosaurio_id'], unique=True, postgresql_where=sa.text('es_principal'))
    op.create_table('interacciones',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('dinosaurio_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.Enum('vista', 'busqueda', 'me_gusta', 'favorito', 'no_me_interesa', name='tipo', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('duracion_seg', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('duracion_seg IS NULL OR duracion_seg >= 0', name=op.f('ck_interacciones_duracion_no_negativa')),
    sa.ForeignKeyConstraint(['dinosaurio_id'], ['dinosaurios.id'], name=op.f('fk_interacciones_dinosaurio_id_dinosaurios'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], name=op.f('fk_interacciones_usuario_id_usuarios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_interacciones'))
    )
    op.create_index(op.f('ix_interacciones_dinosaurio_id'), 'interacciones', ['dinosaurio_id'], unique=False)
    op.create_index('ix_interacciones_usuario_fecha', 'interacciones', ['usuario_id', 'created_at'], unique=False)
    op.create_table('recomendaciones',
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('dinosaurio_id', sa.Integer(), nullable=False),
    sa.Column('modelo_version', sa.String(length=30), nullable=False),
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('explicacion', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['dinosaurio_id'], ['dinosaurios.id'], name=op.f('fk_recomendaciones_dinosaurio_id_dinosaurios'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['modelo_version'], ['modelos.version'], name=op.f('fk_recomendaciones_modelo_version_modelos'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], name=op.f('fk_recomendaciones_usuario_id_usuarios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('usuario_id', 'dinosaurio_id', 'modelo_version', name=op.f('pk_recomendaciones'))
    )
    op.create_index(op.f('ix_recomendaciones_dinosaurio_id'), 'recomendaciones', ['dinosaurio_id'], unique=False)
    op.create_table('registros_fosiles',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('dinosaurio_id', sa.Integer(), nullable=False),
    sa.Column('pais_id', sa.SmallInteger(), nullable=True),
    sa.Column('lat', sa.Float(), nullable=True),
    sa.Column('lng', sa.Float(), nullable=True),
    sa.Column('formacion', sa.String(length=200), nullable=True),
    sa.Column('edad_ma', sa.Float(), nullable=True),
    sa.Column('paleodb_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['dinosaurio_id'], ['dinosaurios.id'], name=op.f('fk_registros_fosiles_dinosaurio_id_dinosaurios'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['pais_id'], ['paises.id'], name=op.f('fk_registros_fosiles_pais_id_paises'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_registros_fosiles')),
    sa.UniqueConstraint('paleodb_id', name=op.f('uq_registros_fosiles_paleodb_id'))
    )
    op.create_index(op.f('ix_registros_fosiles_dinosaurio_id'), 'registros_fosiles', ['dinosaurio_id'], unique=False)
    op.create_index(op.f('ix_registros_fosiles_pais_id'), 'registros_fosiles', ['pais_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_registros_fosiles_pais_id'), table_name='registros_fosiles')
    op.drop_index(op.f('ix_registros_fosiles_dinosaurio_id'), table_name='registros_fosiles')
    op.drop_table('registros_fosiles')
    op.drop_index(op.f('ix_recomendaciones_dinosaurio_id'), table_name='recomendaciones')
    op.drop_table('recomendaciones')
    op.drop_index('ix_interacciones_usuario_fecha', table_name='interacciones')
    op.drop_index(op.f('ix_interacciones_dinosaurio_id'), table_name='interacciones')
    op.drop_table('interacciones')
    op.drop_index('uq_imagenes_principal', table_name='imagenes', postgresql_where=sa.text('es_principal'))
    op.drop_index(op.f('ix_imagenes_dinosaurio_id'), table_name='imagenes')
    op.drop_table('imagenes')
    op.drop_index(op.f('ix_favoritos_dinosaurio_id'), table_name='favoritos')
    op.drop_table('favoritos')
    op.drop_index(op.f('ix_curiosidades_dinosaurio_id'), table_name='curiosidades')
    op.drop_table('curiosidades')
    op.drop_index(op.f('ix_refresh_tokens_usuario_id'), table_name='refresh_tokens')
    op.drop_table('refresh_tokens')
    op.drop_table('preferencias_usuario')
    op.drop_index(op.f('ix_dinosaurios_periodo_id'), table_name='dinosaurios')
    op.drop_index('ix_dinosaurios_nombre_trgm', table_name='dinosaurios', postgresql_using='gin', postgresql_ops={'nombre': 'gin_trgm_ops'})
    op.drop_index('ix_dinosaurios_nombre_cientifico_trgm', table_name='dinosaurios', postgresql_using='gin', postgresql_ops={'nombre_cientifico': 'gin_trgm_ops'})
    op.drop_index(op.f('ix_dinosaurios_dieta_id'), table_name='dinosaurios')
    op.drop_table('dinosaurios')
    op.drop_table('usuarios')
    op.drop_table('periodos')
    op.drop_table('paises')
    op.drop_index('uq_modelos_activo', table_name='modelos', postgresql_where=sa.text('activo'))
    op.drop_table('modelos')
    op.drop_table('dietas')
    # Las extensiones NO se eliminan: son de la base completa y podrÃ­an usarse fuera de Taxodino.
