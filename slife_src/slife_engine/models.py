from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

def now_iso(): return datetime.now(timezone.utc).isoformat(timespec="seconds")

@dataclass
class MarketEntry:
    rank: int; title: str; author: str = ""; price: float | None = None
    rating: float | None = None; review_count: int | None = None
    pub_date: str = ""; genre: str = ""; source: str = ""; url: str = ""
    observed_at: str = field(default_factory=now_iso)
    def to_dict(self): return asdict(self)

@dataclass
class Niche:
    name: str; genre: str; demand_score: float; competition: str
    originality: str; rationale: str; evidence: list = field(default_factory=list)
    def to_dict(self): return asdict(self)

@dataclass
class BookSpec:
    title: str; genre: str; niche: str; narrator: str; voice_profile: dict
    characters: list; structure: str; visual_style: str; status: str = "planned"
    word_count: int = 0; chapter_summaries: list = field(default_factory=list)
    def to_dict(self): return asdict(self)