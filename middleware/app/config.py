from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    fidelity_username: str = ""
    fidelity_password: str = ""
    middleware_host: str = "0.0.0.0"
    middleware_port: int = 8000
    dry_run: bool = True
    database_url: str = "postgresql://alpha:alpha@localhost:5432/alpha"
    gemini_api_key: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
