"""Explicit cost controls. Never reuse platform-internal model credentials."""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()
COUNTIES = ("Multnomah", "Washington", "Clackamas")
SERVICES = ("Physical therapy", "Occupational therapy", "Speech therapy", "Wound care")
CMS_PAGE = "https://data.cms.gov/provider-data/dataset/4pq5-n9py"
CMS_ARCHIVE = "https://data.cms.gov/provider-data/sites/default/files/dataset-archives/current/theme/theme_nursing-homes_current.zip"
OREGON_DIRECTORY = "https://ltclicensing.oregon.gov/"

@dataclass(frozen=True)
class Settings:
    enabled: bool = False
    api_key: str = ""
    model: str = "gpt-5.4-mini"
    base_url: str = "https://api.openai.com/v1"
    timeout_seconds: int = 150

    @classmethod
    def from_env(cls):
        return cls(
            enabled=os.getenv("RESEARCH_ENABLED", "false").lower() == "true",
            api_key=os.getenv("RESEARCH_API_KEY", ""),
            model=os.getenv("RESEARCH_MODEL", "gpt-5.4-mini"),
            base_url=os.getenv("RESEARCH_BASE_URL", "https://api.openai.com/v1"),
        )
