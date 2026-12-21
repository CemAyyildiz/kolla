from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_SECRET = "dev-only-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "sqlite:///./data/nobetci.db"
    jwt_secret: str = INSECURE_DEFAULT_SECRET
    jwt_ttl_minutes: int = 720
    bcrypt_rounds: int = 12
    cors_origins: str = ""

    school_name: str = "Örnek Ortaokulu"
    school_address: str = "Örnek Mah. Okul Sok. No:1, Bornova / İzmir"
    timezone: str = "Europe/Istanbul"
    public_base_url: str = "http://localhost:5173"
    seed_password: str = ""

    critical_claim_s: int = 30
    duty_claim_s: int = 180
    vp_claim_s: int = 120
    principal_claim_s: int = 120
    escalation_tick_s: float = 1.0

    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_reasoning_effort: str = ""
    llm_fallback_base_url: str = ""
    llm_fallback_api_key: str = ""
    llm_fallback_model: str = ""
    llm_fallback_reasoning_effort: str = ""
    llm_timeout_s: float = 20.0
    agent_max_steps: int = 8

    emergency_webhook_url: str = ""
    webhook_secret: str = INSECURE_DEFAULT_SECRET
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = ""
    # Meta WhatsApp Cloud API; takes precedence over Twilio when both are set.
    meta_wa_token: str = ""
    meta_wa_phone_id: str = ""
    meta_graph_version: str = "v25.0"
    # CallMeBot: "<phone>:<apikey>" pairs, comma separated. Each phone opts in by itself and
    # only receives messages addressed to it. Takes precedence over Meta and Twilio.
    callmebot_keys: str = ""

    evidence_dir: str = "data/evidence"
    retention_days: int = 30
    max_frame_bytes: int = 5 * 1024 * 1024
    max_video_bytes: int = 60 * 1024 * 1024
    motion_threshold: float = 0.015
    trigger_cooldown_s: float = 20.0
    enable_yolo: bool = False
    pattern_threshold: int = 3
    # A new clip from a place with a live incident of the same level joins that incident.
    merge_window_s: int = 180
    # A fight nobody has seen on camera for this long is considered over: the incident
    # settles by itself and nobody has to tap anything to say they dealt with it.
    quiet_settle_s: int = 75
    # Demo only: a video played on a phone held up to the camera stands in for the scene.
    screen_replay_demo: bool = False
    # Public demo: the demo password is shown on the login page, and changes that would lock
    # other visitors out or break routing (passwords, staff, duty shifts) are refused.
    public_demo: bool = False

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_base_url and self.llm_model)

    def validate_for_production(self) -> None:
        if self.environment != "production":
            return
        weak = [
            name
            for name in ("jwt_secret", "webhook_secret")
            if getattr(self, name) == INSECURE_DEFAULT_SECRET or len(getattr(self, name)) < 24
        ]
        if weak:
            raise RuntimeError(f"Set strong values in .env for: {', '.join(weak)}")


@lru_cache
def get_settings() -> Settings:
    return Settings()
