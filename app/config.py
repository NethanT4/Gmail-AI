from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Load .env into the environment so Pydantic AI and Settings find XAI_API_KEY.
load_dotenv()


class Settings(BaseSettings):
    google_client_id: str
    google_client_secret: str
    google_refresh_token: str
    database_url: str
    groq_api_key: str = ""
    classifier_model: str = "groq:openai/gpt-oss-120b"
    agent_model: str = "groq:openai/gpt-oss-20b"
    poll_interval_seconds: int = 60
    dashboard_username: str = "admin"
    dashboard_password: str = ""
    run_poller: bool = False


settings = Settings()