import os
import streamlit as st
import pandas as pd
import plotly.express as px

from github_client import GitHubClient, GitHubAPIError, parse_repo_url
from tools import RepositoryInfoTool, LanguageAnalyzerTool, ReadmeReaderTool
from agent import RepositoryAnalystAgent
from memory_store import MemoryStore

st.set_page_config(page_title="RepoPilot AI", page_icon="🚀", layout="wide")

st.markdown("""
<style>
.stApp { background: #0d1117; color: #e6edf3; }
[data-testid="stSidebar"] { background: #161b22; }
.block-container { padding-top: 1.7rem; max-width: 1450px; }
.repo-card { background:#161b22; border:1px solid #30363d; border-radius:12px;
 padding:16px 18px; min-height:105px; }
.repo-label { color:#8b949e; font-size:0.82rem; }
.repo-value { color:#e6edf3; font-size:1.65rem; font-weight:700; margin-top:5px; }
.activity { background:#161b22; border:1px solid #30363d; border-radius:10px;
 padding:10px 12px; margin:6px 0; font-size:0.88rem; }
.small-muted { color:#8b949e; font-size:0.86rem; }
h1,h2,h3 { color:#e6edf3; }
</style>
""", unsafe_allow_html=True)

st.title("🚀 RepoPilot AI")
st.caption("Your AI-powered GitHub repository analyst")

if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "activity" not in st.session_state:
    st.session_state.activity = []
if "repo_url" not in st.session_state:
    st.session_state.repo_url = ""

with st.sidebar:
    st.header("⚙️ Configuration")
    gemini_key = st.text_input("Gemini API key", type="password",
                               value=os.getenv("GEMINI_API_KEY", ""),
                               help="Stored only for this Streamlit session. You can also set GEMINI_API_KEY as a secret.")
    if gemini_key:
        st.success("API key provided")
    else:
        st.info("Add a Gemini key to enable AI analysis and chat.")
    st.divider()
    st.subheader("Optional long-term memory")
    mongo_uri = st.text_input("MongoDB Atlas URI", type="password",
                              value=os.getenv("MONGODB_URI", ""))
    mongo_db = st.text_input("Database name", value=os.getenv("MONGODB_DATABASE", "repopilot"))
    st.caption("MongoDB is optional. Without it, session memory still works.")
    st.divider()
    if st.button("＋ New Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.activity = []
        st.rerun()
    if st.button("Clear Analysis", use_container_width=True):
        st.session_state.analysis = None
        st.session_state.repo_url = ""
        st.session_state.messages = []
        st.session_state.activity = []
        st.rerun()

memory = MemoryStore(mongo_uri=mongo_uri or None, database=mongo_db)

repo_url = st.text_input("GitHub repository URL",
                         placeholder="https://github.com/owner/repository",
                         value=st.session_state.repo_url)
col_a, col_b = st.columns([1, 5])
with col_a:
    analyze = st.button("🔍 Analyze Repository", type="primary", use_container_width=True)

if analyze:
    try:
        owner, repo = parse_repo_url(repo_url)
        client = GitHubClient()
        st.session_state.activity = []
        with st.spinner("Fetching repository information, languages and README..."):
            info = RepositoryInfoTool(client=client)._run(owner, repo)
            st.session_state.activity.append("Repository Info Tool executed: GET /repos/{owner}/{repo}")
            languages = LanguageAnalyzerTool(client=client)._run(owner, repo)
            st.session_state.activity.append("Language Analyzer Tool executed: GET /repos/{owner}/{repo}/languages")
            readme = ReadmeReaderTool(client=client)._run(owner, repo)
            st.session_state.activity.append("README Reader Tool executed: GET /repos/{owner}/{repo}/readme")
        st.session_state.analysis = {"owner": owner, "repo": repo, "info": info,
                                     "languages": languages, "readme": readme}
        st.session_state.repo_url = repo_url
        st.session_state.messages = []
        memory.remember_repository(owner, repo, info.get("description", ""))
        st.success("Repository data loaded successfully.")
    except (ValueError, GitHubAPIError) as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Unexpected error: {exc}")

analysis = st.session_state.analysis
if analysis:
    info = analysis["info"]
    st.markdown(f"## [{info.get('full_name', analysis['owner'] + '/' + analysis['repo'])}]({info.get('html_url', repo_url)})")
    st.write(info.get("description") or "No repository description provided.")
    stats = st.columns(5)
    for col, label, value in zip(
        stats, ["⭐ Stars", "🍴 Forks", "🧩 Open issues", "👤 Owner", "🔒 Visibility"],
        [f"{info.get('stargazers_count', 0):,}", f"{info.get('forks_count', 0):,}",
         f"{info.get('open_issues_count', 0):,}", info.get("owner", {}).get("login", analysis["owner"]),
         info.get("visibility", "public")]
    ):
        with col:
            st.markdown(f'<div class="repo-card"><div class="repo-label">{label}</div><div class="repo-value">{value}</div></div>', unsafe_allow_html=True)

    left, right = st.columns([1.05, 1])
    with left:
        st.subheader("Programming languages")
        lang = analysis["languages"]
        if lang:
            df = pd.DataFrame([{"Language": k, "Bytes": v} for k, v in lang.items()])
            fig = px.pie(df, names="Language", values="Bytes", hole=0.48,
                         template="plotly_dark")
            fig.update_layout(paper_bgcolor="#0d1117", plot_bgcolor="#0d1117",
                              margin=dict(t=10, b=10, l=10, r=10))
            st.plotly_chart(fig, use_container_width=True)
            total = sum(lang.values())
            for name, count in sorted(lang.items(), key=lambda x: x[1], reverse=True):
                st.caption(f"{name}: {count / total:.1%} · {count:,} bytes")
        else:
            st.info("No language data was returned by GitHub.")
    with right:
        st.subheader("README overview")
        st.markdown(analysis["readme"].get("summary") or "No README summary available.")
        with st.expander("View README content"):
            st.code(analysis["readme"].get("content") or "README not found.", language="markdown")

    st.divider()
    st.subheader("💬 Ask RepositoryAnalystAgent")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    question = st.chat_input("Ask about architecture, setup, dependencies, code organization...")
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        if not gemini_key:
            answer = "Please add your Gemini API key in the sidebar to enable AI-powered answers. The repository data above is fetched directly from GitHub."
        else:
            try:
                agent = RepositoryAnalystAgent(api_key=gemini_key)
                with st.spinner("RepositoryAnalystAgent is thinking..."):
                    answer = agent.answer(question, analysis, st.session_state.messages[:-1])
                st.session_state.activity.append("RepositoryAnalystAgent executed a Gemini-backed follow-up analysis.")
            except Exception as exc:
                answer = f"AI request failed: {exc}"
        st.session_state.messages.append({"role": "assistant", "content": answer})
        with st.chat_message("assistant"):
            st.markdown(answer)

    st.subheader("🛠️ Agent Activity")
    if st.session_state.activity:
        for item in st.session_state.activity:
            st.markdown(f'<div class="activity">✓ {item}</div>', unsafe_allow_html=True)
    else:
        st.caption("Tool activity will appear here after analysis.")
else:
    st.info("Enter a public GitHub repository URL and select **Analyze Repository** to begin.")
    st.markdown("**What RepoPilot does**")
    st.markdown("- Retrieves repository metadata using GitHub's public REST API.\n- Inspects language usage and README documentation.\n- Uses a CrewAI analyst powered by Gemini for technical follow-up questions.")
