import json
import sqlite3
from typing import Dict, List, Optional, Any


class SessionMemoryManager:
    """
    L5 Conversational Memory Manager backed by SQLite.
    Persists active search topic, modality/size/license constraints,
    last retrieved dataset IDs, and conversation turn history.
<<<<<<< HEAD
    
=======
>>>>>>> cd2c883e7e7c9ec32aca4779b5ab391c00c9f3cf
    """

    def __init__(self, db_path: str = "session_memory.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    active_topic TEXT,
                    modality TEXT,
                    max_size_gb REAL,
                    license_filter TEXT,
                    last_shown_ids TEXT,
                    history TEXT
                )
                """
            )
            conn.commit()

    def get_state(self, session_id: str) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT active_topic, modality, max_size_gb, license_filter, last_shown_ids, history "
                "FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()

        if not row:
            state = {
                "session_id": session_id,
                "active_topic": None,
                "modality": None,
                "max_size_gb": None,
                "license_filter": None,
                "last_shown_ids": [],
                "history": [],
            }
            self.save_state(state)
            return state

        return {
            "session_id": session_id,
            "active_topic": row[0],
            "modality": row[1],
            "max_size_gb": row[2],
            "license_filter": row[3],
            "last_shown_ids": json.loads(row[4]) if row[4] else [],
            "history": json.loads(row[5]) if row[5] else [],
        }

    def save_state(self, state: Dict[str, Any]) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO sessions
                (session_id, active_topic, modality, max_size_gb, license_filter, last_shown_ids, history)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    state["session_id"],
                    state.get("active_topic"),
                    state.get("modality"),
                    state.get("max_size_gb"),
                    state.get("license_filter"),
                    json.dumps(state.get("last_shown_ids", [])),
                    json.dumps(state.get("history", [])[-10:]),  # Keep last 10 turns
                ),
            )
            conn.commit()

    def reset_filters(self, session_id: str) -> Dict[str, Any]:
        state = self.get_state(session_id)
        state["modality"] = None
        state["max_size_gb"] = None
        state["license_filter"] = None
        self.save_state(state)
        return state