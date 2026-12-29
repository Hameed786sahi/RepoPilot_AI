"""Single CrewAI repository analyst agent using Gemini with retry/fallback handling."""
import os
import time
from typing import Any

MODEL_CANDIDATES = ("gemini/gemini-2.5-flash", "gemini/gemini-2.0-flash")

def _is_retryable(exc: Exception) -> bool:
    message = str(exc).lower()
    return any(term in message for term in ("503", "429", "resource_exhausted", "unavailable", "rate limit", "overloaded"))

class RepositoryAnalystAgent:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Gemini API key is required.")
        os.environ["GEMINI_API_KEY"] = self.api_key

    def answer(self, question: str, repository_context: dict[str, Any],
               history: list[dict[str, str]] | None = None) -> str:
        try:
            from crewai import Agent, Task, Crew, Process, LLM
            from tools import RepositoryInfoTool, LanguageAnalyzerTool, ReadmeReaderTool
        except ImportError as exc:
            raise RuntimeError("CrewAI is not installed. Install requirements.txt and restart the app.") from exc

        info = repository_context.get("info", {})
        context = {
            "repository": info,
            "languages": repository_context.get("languages", {}),
            "readme_excerpt": repository_context.get("readme", {}).get("content", "")[:12000]
        }
        history_text = "\n".join(
            f"{item.get('role', 'user')}: {item.get('content', '')}"
            for item in (history or [])[-8:]
        )
        prompt = (
            "Analyze only the supplied public repository evidence. Clearly distinguish facts from "
            "reasonable inferences, and say when the evidence is insufficient. Do not claim to have "
            "inspected source files that are not supplied. Give practical, technically accurate answers.\n\n"
            f"Repository evidence:\n{context}\n\nRecent conversation:\n{history_text}\n\n"
            f"User question: {question}"
        )
        last_error = None
        for model in MODEL_CANDIDATES:
            for attempt in range(3):
                try:
                    llm = LLM(model=model, api_key=self.api_key, temperature=0.2)
                    analyst = Agent(
                        role="GitHub Repository Analyst",
                        goal="Explain repository structure, technology choices, documentation and technical implications using evidence.",
                        backstory="You are RepositoryAnalystAgent, a careful software engineering analyst. You never invent repository facts.",
                        llm=llm,
                        tools=[RepositoryInfoTool(), LanguageAnalyzerTool(), ReadmeReaderTool()],
                        verbose=False, allow_delegation=False
                    )
                    task = Task(
                        description=prompt,
                        expected_output="A clear answer with evidence-based findings, caveats and actionable guidance.",
                        agent=analyst
                    )
                    result = Crew(agents=[analyst], tasks=[task], process=Process.sequential,
                                  verbose=False).kickoff()
                    return str(result)
                except Exception as exc:
                    last_error = exc
                    if not _is_retryable(exc):
                        break
                    if attempt < 2:
                        time.sleep(1.5 * (2 ** attempt))
        raise RuntimeError(f"Gemini/CrewAI request failed after retries and model fallbacks: {last_error}")
