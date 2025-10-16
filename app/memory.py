from collections import defaultdict, deque
from threading import Lock
from dataclasses import dataclass, field
import time
from typing import Dict, List, Optional


@dataclass
class Message:
    role: str
    text: str
    ts: float


@dataclass
class Session:
    history: deque = field(default_factory=lambda: deque(maxlen=50))
    last_route: Optional[str] = None
    last_extracted: Optional[dict] = None
    lock: Lock = field(default_factory=Lock)


_sessions: Dict[str, Session] = defaultdict(Session)


def get_session(user_id: str) -> Session:
    return _sessions[user_id]


def append_message(user_id: str, role: str, text: str):
    s = get_session(user_id)
    with s.lock:
        s.history.append(Message(role=role, text=text, ts=time.time()))


def get_recent(user_id: str, n: int = 6) -> List[Dict]:
    s = get_session(user_id)
    with s.lock:
        recent = list(s.history)[-n:]
        return [{"role": msg.role, "text": msg.text, "ts": msg.ts} for msg in recent]
