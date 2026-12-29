"""Session-friendly memory with optional MongoDB Atlas persistence."""
from datetime import datetime, timezone
import streamlit as st

class MemoryStore:
    def __init__(self, mongo_uri: str | None = None, database: str = "repopilot"):
        self.collection = None
        if mongo_uri:
            try:
                from pymongo import MongoClient
                client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2500)
                client.admin.command("ping")
                self.collection = client[database]["repository_history"]
            except Exception:
                # MongoDB is optional; the application continues with session memory.
                self.collection = None

    def remember_repository(self, owner: str, repo: str, description: str = "") -> None:
        item = {"owner": owner, "repo": repo, "description": description,
                "analyzed_at": datetime.now(timezone.utc).isoformat()}
        st.session_state.setdefault("repository_history", [])
        st.session_state.repository_history.append(item)
        st.session_state.repository_history = st.session_state.repository_history[-20:]
        if self.collection is not None:
            try:
                self.collection.update_one({"owner": owner, "repo": repo},
                                           {"$set": item}, upsert=True)
            except Exception:
                pass

    def recent_repositories(self) -> list[dict]:
        return list(st.session_state.get("repository_history", []))
