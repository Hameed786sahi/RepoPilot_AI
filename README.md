# RepoPilot AI – GitHub Repository Analyst Agent

RepoPilot AI is a Streamlit dashboard that inspects public GitHub repositories and lets users ask technical follow-up questions through one CrewAI agent powered by Google Gemini.

## Features

- Public GitHub REST API access; no GitHub token is required for public repositories.
- Three real tools: repository metadata, language byte counts and README retrieval/decoding.
- Repository statistics and a programming-language chart.
- README display and documentation excerpt.
- One `RepositoryAnalystAgent` for Gemini-backed follow-up questions.
- Session-based short-term memory and optional MongoDB Atlas repository history.
- Retry with exponential backoff for common Gemini 429/503 errors and fallback model IDs.
- Streamlit Community Cloud deployment support.

## Requirements

- Python 3.12
- A Google Gemini API key for AI chat (repository data fetching works without it).
- Optional MongoDB Atlas connection string for persistent repository history.

## Run locally

1. Install Python 3.12.
2. Download or clone this project and open a terminal in the project folder.
3. Create and activate a virtual environment:

   **Windows PowerShell**
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS/Linux**
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```

4. Install packages:
   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
5. Start the app:
   ```bash
   streamlit run app.py
   ```
6. Open the local URL printed by Streamlit (usually `http://localhost:8501`).

Paste a public GitHub URL such as `https://github.com/streamlit/streamlit` and click **Analyze Repository**.

## API key and secrets

Do not commit API keys or MongoDB credentials to GitHub.

For local use, either enter the Gemini key in the app sidebar or set an environment variable.

**PowerShell (current terminal only):**
```powershell
$env:GEMINI_API_KEY="your-gemini-api-key"
```

For Streamlit Community Cloud, open your deployed app's **Settings → Secrets** and add:

```toml
GEMINI_API_KEY = "your-gemini-api-key"
MONGODB_URI = "mongodb+srv://..."
MONGODB_DATABASE = "repopilot"
```

MongoDB entries are optional. If omitted or unreachable, the app uses Streamlit session state.

## Deploy using a browser (Streamlit Community Cloud)

1. Sign in to GitHub and create a new **public** repository (for example, `repopilot-ai`).
2. Upload the seven project files from this ZIP to the repository root using **Add file → Upload files**.
3. Commit the uploaded files to the main branch.
4. Visit [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
5. Select **Create app**, then choose your repository, branch (`main`) and main file path (`app.py`).
6. Select **Deploy** and wait for dependency installation and startup.
7. Open **App settings → Secrets**, paste the TOML secrets shown above (at minimum `GEMINI_API_KEY` for AI chat), save, and reboot the app if prompted.
8. Test a public repository URL and then ask a follow-up question.

## Project structure

```text
RepoPilot_AI/
├── app.py
├── agent.py
├── tools.py
├── github_client.py
├── memory_store.py
├── requirements.txt
└── README.md
```

## Notes and limitations

- GitHub's unauthenticated API has rate limits. A 403 response may mean the limit was reached; wait and retry.
- The app fetches repository metadata, languages and README. It does not clone the repository or inspect arbitrary source files. The agent is instructed not to claim otherwise.
- README content is shown with a bounded excerpt in the agent prompt; the UI displays the returned README content.
- MongoDB persistence is optional and failures fall back silently to session memory.
- Gemini model availability can vary by account and region. The app tries `gemini-2.5-flash` and then `gemini-2.0-flash`; confirm current model access if both fail.
- Gemini, MongoDB Atlas and Streamlit Community Cloud are not bundled credentials and require user-side configuration.
