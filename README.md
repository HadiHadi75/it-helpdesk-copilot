# IT Helpdesk Copilot

A local IT helpdesk assistant that answers questions from fictional policies
and creates support tickets after human approval.

- **RAG:** Searches policy sections with ChromaDB and uses Ollama to generate
  answers with citations. The interface shows the retrieved passages.
- **LangGraph:** Routes policy questions and pauses ticket drafts for approval.
- **MCP:** Calls a FastMCP tool to save approved tickets to local SQLite.
- **Interface:** Gradio.

## Run locally on Windows

Install Python 3.13 and Ollama. From the repository folder, run:

```powershell
ollama pull embeddinggemma
ollama pull qwen2.5:3b
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\app.py
```

Open the local URL printed in the terminal. No OpenAI API key is required.

## Try the demo

1. Ask "Can I use the VPN from my personal laptop?" and inspect the cited policy.
2. Ask "How much parental leave do I get?" and check how the app handles missing evidence.
3. Draft a support ticket, reject it, then approve a new draft and check the ticket ID.