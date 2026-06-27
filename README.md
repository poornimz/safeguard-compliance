# 🚀 SafeCart Compliance Copilot

SafeCart Compliance Copilot is an enterprise-grade safety and compliance pipeline for e-commerce platforms. Built on the **ADK 2.0 Agentic Architecture**, it dynamically intercept user listings, filters out security threats, redacts secrets, and routes compliance evaluation to specialized safety and cross-border trade agents.

![Cover Banner](assets/cover_page_banner.png)

---

## 🏗️ System Architecture

The pipeline consists of a multi-agent reasoning graph combined with active security filters and a local Model Context Protocol (MCP) server.

![Architecture Diagram](assets/architecture_diagram.png)

### Core Pillars

1. **Active Security Checkpoint**: Prepend as the first node in the graph, it scrubs sensitive credentials (like Google API keys) and defends against script injection attacks.
2. **Orchestrator Agent**: Analyzes incoming listings and dynamically decides which sub-agents need to audit the listings.
3. **PolicyGuardAgent**: Inspects listing safety, toxicity, spam, and inappropriate items using local MCP tools.
4. **CrossBorderComplianceAgent**: Audits international customs restrictions, tariffs, and export control regulations.
5. **Compliance MCP Server**: A stdio-based tool server providing keyword checking and automated legal warning generation.
6. **Premium Web UI Dashboard**: A dark-themed, glassmorphic interactive playground for real-time compliance audits.

---

## 🛠️ Technology Stack

- **Framework**: google-adk (Agent Development Kit 2.3)
- **Runtime**: Python 3.11, uv Package Manager
- **Backend API**: FastAPI, Uvicorn
- **Frontend Layer**: Vanilla HTML5, CSS3 (Custom HSL Dark System), JavaScript ES6
- **Model Integration**: Gemini 2.5 Flash

---

## 📂 Project Directory Structure

```
safecart-compliance/
├── assets/
│   ├── architecture_diagram.png
│   └── cover_page_banner.png
├── frontend/
│   └── index.html                # Custom visual dashboard UI
├── safecart_compliance/
│   ├── __init__.py
│   ├── agent.py                  # Core agent graph & workflows
│   ├── config.py                 # Unified configuration
│   └── mcp_server.py             # Compliance MCP tool server
├── pyproject.toml                # Locked project dependencies
├── run_server.py                 # FastAPI runner (serves custom dashboard)
└── README.md                     # Portfolio submission writeup
```

---

## 🚀 Getting Started

### 1. Verify Prerequisites
Ensure you have `python` (3.11+), `uv`, and `git` installed.

### 2. Install Dependencies
Run the following command at the project root to synchronize dependencies and build the virtual environment:
```bash
uv sync
```

### 3. Run the Compliance Server
Run the launch script to start the backend engine and mount the custom frontend:
```bash
uv run python run_server.py
```
Open [http://127.0.0.1:18081](http://127.0.0.1:18081) in your browser to access the dashboard.

---

## 🔍 Agent & Checkpoint Specifications

### Active Security Checkpoint
Before any LLM reasoning, the security gate intercepts text inputs to:
- **Redact API Keys & Secrets**: Standard regex patterns check for keys like `AIzaSy...` or `sk-...` and redact them with `[REDACTED_CREDENTIAL]`.
- **Detect Script Injections**: Catches payloads containing `<script>`, HTML event handlers (`onload`, `onerror`), and SQL injection keywords.

### Compliance MCP Tools
Exposed via stdio using `FastMCP`:
- `check_keywords`: Scans for restricted or illegal product keywords (e.g. explosives, weapons).
- `generate_legal_warning`: Auto-generates legal disclaimers based on danger level and classifications.
