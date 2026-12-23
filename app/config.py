from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str

    gemini_api_key: str
    gemini_model: str = "gemini-2.5-flash"

    slack_incoming_webhook_url: str = ""
    slack_bot_token: str = ""
    slack_signing_secret: str = ""
    slack_approval_channel_id: str = ""

    gong_base_url: str = ""  # each company has its own, e.g. https://us-12345.api.gong.io
    gong_access_key: str = ""
    gong_access_key_secret: str = ""
    gong_flow_id: str = ""

    default_sdr_email: str = ""

    # When set, every request except /health must send it in X-Service-Token.
    service_token: str = ""

    port: int = 8000
    log_level: str = "info"


settings = Settings()  # type: ignore[call-arg]
