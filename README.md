# AI Multi-Tool Agent

A production-ready, clean, and modular Tool-Use AI Agent built from scratch using Python 3.11, OpenAI GPT models, LangChain, and Streamlit. The agent autonomously decides which tool to use based on the user's query and executes the reasoning invisibly while showing intermediate statuses and tool badges in the UI.

---

## Architecture Diagram

The system comprises three core layers: the **Streamlit Frontend UI**, the **LangChain Agent Coordinator**, and the **Specialized Tool Suite**.

```mermaid
graph TD
    User([User Query]) --> UI[Streamlit UI]
    UI --> Agent[LangChain Agent Coordinator]
    Agent --> LLM{GPT Model Router}
    
    LLM -- Direct Answer --> Agent
    LLM -- Tool Call Request --> ToolExecutor[Tool Execution Manager]
    
    ToolExecutor --> Tool1[Calculator]
    ToolExecutor --> Tool2[DuckDuckGo Search]
    ToolExecutor --> Tool3[Wikipedia Search]
    ToolExecutor --> Tool4[PDF Reader]
    ToolExecutor --> Tool5[CSV Analyzer]
    ToolExecutor --> Tool6[SQLite DB]
    ToolExecutor --> Tool7[Python Code Executor]
    
    Tool1 --> Agent
    Tool2 --> Agent
    Tool3 --> Agent
    Tool4 --> Agent
    Tool5 --> Agent
    Tool6 --> Agent
    Tool7 --> Agent
    
    Agent --> FinalResponse[Synthesized Response Card]
    FinalResponse --> UI
```

---

## Agent Logic Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Streamlit UI
    participant Agent as LangChain Agent
    participant LLM as OpenAI GPT Model
    participant Tool as Tool Suite

    User->>UI: Submit query (e.g. "What is 567 * 89?")
    UI->>Agent: Send query + chat history
    Agent->>LLM: Send system prompt + history + query
    Note over LLM: Model thinks & decides<br/>if tool is needed.
    alt Tool needed
        LLM-->>Agent: Request Tool Call (Calculator, input: '567*89')
        Agent->>UI: Stream Event: "tool_start" (Calculator)
        Agent->>Tool: Execute calculator_tool('567*89')
        Tool-->>Agent: Return result ('50463')
        Agent->>UI: Stream Event: "tool_end" (result: '50463')
        Agent->>LLM: Send tool result '50463'
    end
    LLM-->>Agent: Generate final response text
    Agent->>UI: Stream Event: "final_output"
    UI->>User: Display final response + Badges (Calculator)
```

---

## Project Structure

```
tool-use-agent/
├── .env.example          # Environment variables template
├── .env                  # Environment file for active API Key
├── requirements.txt      # Project dependencies
├── README.md             # Documentation, setup guide, architecture
├── config.py             # App configuration, directory management
├── prompts.py            # System prompts for reasoning limits
├── utils.py              # Seeding sqlite DB, custom logger, timing helper
├── tools.py              # Safe math eval, Wiki, DDG search, PDF/CSV/SQL/Python executors
├── agent.py              # LangChain integration, OpenAI binding, streaming
└── app.py                # Streamlit UI, file indexing, styles
```

---

## Available Tools

1. **Calculator**: Safe evaluations of basic arithmetic, powers, trigonometry, and roots.
2. **DuckDuckGo Search**: Fetches recent search page snippet snippets for up-to-date facts.
3. **Wikipedia Search**: Fetches search page summaries with auto-suggest disabled to prevent redirect ID errors.
4. **PDF Reader**: Extracts text and isolates paragraph matches for uploaded PDFs.
5. **CSV Analyzer**: Displays schema headers, missing values statistics, and basic numeric columns means/ranges.
6. **SQLite Database**: Runs SQL syntax directly. Operates on `employees.db` or uploaded databases.
7. **Python Code Executor**: Subprocess script execution using the Agg non-blocking backend. Supports chart plotting.

---

## Installation & Setup

### Prerequisites
- Python 3.11+
- An OpenAI API Key

### Step 1: Clone or Copy the Repository
Navigate to the directory:
```bash
cd "d:\Project\Streamlit Projects\Agent 2"
```

### Step 2: Set up Virtual Environment
Initialize a clean virtual environment and activate it:
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
Install all library requirements:
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Create a `.env` file in the root directory:
```bash
copy .env.example .env
```
Open the `.env` file and insert your API key:
```env
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxx
```

---

## How to Run

Launch the Streamlit web application:
```bash
.venv\Scripts\streamlit run app.py
```
This command will launch the development server, opening the app automatically in your default browser at `http://localhost:8501`.

---

## Troubleshooting & Engineering Fixes

### 1. CP1252 Terminal Encoding (`UnicodeEncodeError` on `₹` / Indian Rupee Symbol)
- **Problem**: On Windows environments, printing the Rupee symbol (`₹`) or other special unicode characters to the standard console stdout results in a `UnicodeEncodeError: 'charmap' codec can't encode...`.
- **Solution**: 
  1. Disabled verbose console stdout log outputs in LangChain's `AgentExecutor` (by setting `verbose=False`).
  2. Configured the file logger in `utils.py` to write strictly using `encoding="utf-8"` and removed the console `StreamHandler()` handler.

### 2. DuckDuckGo Search Rate-Limiting & Specificity Blocks
- **Problem**: The agent executing multiple concurrent search queries in a short timeframe is flagged/rate-limited by free search engines. Additionally, overly specific query formats (like `cheapest flights from Mumbai to Goa this weekend`) can return empty results.
- **Solution**:
  1. Added a **1.5-second rate-limiting delay** between sequential queries.
  2. Added string formatting to sanitize special characters (like `₹`) in URLs.
  3. Integrated a **broad query fallback mechanism**: if a specific search query returns no results, the search tool automatically simplifies the query to the first 4 words and retries.

### 3. Streamlit Sidebar Collapsed Expand Control (The `>` arrow)
- **Problem**: Hiding the standard Streamlit header bar (`stHeader`) to create a clean minimalist layout inadvertently hides the collapse/expand toggle button for the sidebar.
- **Solution**: Configured the header styling to be transparent (`background: transparent !important`) rather than completely hidden, allowing users to expand the sidebar when collapsed by Streamlit.
