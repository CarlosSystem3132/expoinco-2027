"""Configuración por variables de entorno. Ningún secreto se escribe en el código (AGENTS.md)."""

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    entorno: str = "prueba"

    # Motor asíncrono: la API es la única que escribe en la base (docs/06)
    database_url: str = "postgresql+asyncpg://usuario:clave@localhost:5432/expoinco"

    jwt_secret: str = ""
    jwt_access_minutes: int = 15
    jwt_refresh_days: int = 30
    jwt_algoritmo: str = "HS256"

    cors_origenes: str = ""

    # Reglas de negocio configurables (docs/07)
    retencion_minutos: int = 10
    negociacion_dias: int = 3
    aviso_vencimiento_horas: int = 24
    zona_horaria: str = "America/La_Paz"

    turnstile_secret: str = ""
    turnstile_activo: bool = False

    secreto_tareas: str = ""

    r2_endpoint: str = ""
    r2_bucket: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""

    relay_url: str = ""
    relay_secreto: str = ""

    # Alternativa gratuita al relay de Hostinger (docs/20): API HTTPS de Resend.
    # Si hay relay_url, el relay tiene prioridad; si no, y hay resend_api_key, se usa
    # Resend (plan gratuito: 100 correos/día). Ninguno de los dos va al repositorio.
    resend_api_key: str = ""
    resend_remitente: str = ""

    clave_maestra_ia: str = ""

    # Observabilidad opcional y sin datos personales (RNF-05)
    sentry_dsn: str = ""

    admin_correo: str = ""
    admin_password: str = ""
    admin_whatsapp: str = ""

    @field_validator("cors_origenes")
    @classmethod
    def _sin_espacios(cls, v: str) -> str:
        return v.strip()

    @property
    def lista_cors(self) -> list[str]:
        return [o.strip() for o in self.cors_origenes.split(",") if o.strip()]

    @property
    def es_produccion(self) -> bool:
        return self.entorno.lower() in {"produccion", "producción", "prod"}

    def validar_arranque(self) -> None:
        """Falla pronto y claro si falta un secreto imprescindible."""
        faltan = []
        if not self.jwt_secret:
            faltan.append("JWT_SECRET")
        if not self.database_url:
            faltan.append("DATABASE_URL")
        if self.es_produccion:
            for nombre, valor in (
                ("SECRETO_TAREAS", self.secreto_tareas),
                ("CLAVE_MAESTRA_IA", self.clave_maestra_ia),
            ):
                if not valor:
                    faltan.append(nombre)
        if faltan:
            raise RuntimeError("Faltan variables de entorno obligatorias: " + ", ".join(faltan))


@lru_cache
def get_settings() -> Settings:
    return Settings()
