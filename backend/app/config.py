from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "SkillBridge API"
    APP_VERSION: str = "1.1.0"

    # Supabase Configuration (leave empty for local persistent SQLite Demo Mode)
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""

    # OpenAI-compatible AI API Configuration (leave empty for Demo AI Mode)
    AI_API_KEY: str = ""
    AI_MODEL: str = "gpt-4o-mini"
    AI_BASE_URL: str = "https://api.openai.com/v1"

    # Isolated Remote Code Execution Sandbox (e.g., Piston or Judge0; leave empty for clearly labelled Preview/Static Mode)
    CODE_EXECUTION_API_URL: str = ""
    CODE_EXECUTION_API_KEY: str = ""
    CODE_EXECUTION_PROVIDER: str = "piston"

    # Live Job Providers & Daily Synchronization
    LINKEDIN_ACCESS_TOKEN: str = ""
    LINKEDIN_PARTNER_API_URL: str = ""
    REMOTIVE_API_URL: str = "https://remotive.com/api/remote-jobs?limit=50"
    ARBEITNOW_API_URL: str = "https://www.arbeitnow.com/api/job-board-api"
    JOB_SYNC_CRON_SECRET: str = ""
    ENABLE_DAILY_JOB_SYNC: bool = True

    # Security & Persistence
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    FRONTEND_ORIGIN_REGEX: str = ""
    AUTH_SECRET: str = "skillbridge-dev-secret-change-in-production-92a7f3"
    DEMO_SQLITE_PATH: str = "./skillbridge_demo.db"

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.SUPABASE_URL.strip() and self.SUPABASE_SERVICE_ROLE_KEY.strip())

    @property
    def is_ai_configured(self) -> bool:
        return bool(self.AI_API_KEY.strip())

    @property
    def is_code_sandbox_configured(self) -> bool:
        return bool(self.CODE_EXECUTION_API_URL.strip())

    @property
    def is_linkedin_configured(self) -> bool:
        return bool(self.LINKEDIN_ACCESS_TOKEN.strip() and self.LINKEDIN_PARTNER_API_URL.strip())


settings = Settings()
