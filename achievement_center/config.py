from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    env: str = "production"
    auth_mode: str = "session_callback"
    intelligence_provider: str = "injected_provider"
    research_provider: str = "fixture_disabled"

settings = Settings()
