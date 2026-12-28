# IntelliCore AI – Enterprise Knowledge and Decision Assistant

## Portfolio walkthrough

Open the sample workspace and ask “Compare Q1 and Q2 revenue and explain the change”. Use the SQL panel to show how the answer was calculated. Show the South decrease and page 1. Explain why a stockout is a possible explanation and why the dataset cannot prove the financial impact. Open the exported PDF.

Next, demonstrate a missing fact with “What dental insurance is offered?” Then open Evaluation. Say how many checks passed, failed or were skipped on your machine, along with what each check covers.

## Questions to prepare for interviews

**Why use two models?** All-MiniLM turns text into numerical vectors for comparing passages. Llama 3.2 1B reads selected passages and drafts the response. Running them sequentially reduces simultaneous memory demand.

**What does RAG mean here?** The program retrieves matching PDF passages at question time and gives them to a local language model. It keeps page numbers with the text. Uploading a file does not train the model.

**Why use SQLite for calculations?** Counting and summing are deterministic database operations. A restricted English parser maps the request to a query plan. The UI shows the SQL and parameters for inspection. The parser cannot translate all natural language.

**What is LangGraph doing?** It coordinates a conditional sequence of Python functions. A table-only question skips retrieval. A combined comparison can calculate a change, identify a region, look up evidence for that region and compose a report. This is a bounded workflow, without autonomous access to the database or operating system.

**How would you improve it?** Test a larger set of unseen questions, reject ambiguous filters, add better citation validation and measure CPU latency and memory. For shared deployment, redesign authentication and file handling and get a security review.

## Before adding it to a résumé

Run the application yourself. Modify a sample, rerun the analysis and explain your change. Keep only claims you can demonstrate. Avoid presenting a small demo pass count as an accuracy percentage over arbitrary company data.

Example after you have verified the work

- Built a local React and FastAPI decision assistant combining PDF retrieval, constrained English-to-SQL analysis and downloadable reports.
- Implemented a LangGraph workflow to compare regional performance and retrieve page-level evidence using Ollama, All-MiniLM and Llama 3.2.
- Tested spreadsheet aggregation, retrieval ranking, missing-evidence handling and isolation between local accounts.

Only publish fictional examples. Review the repository contents before sharing. Leave local data, accounts, model weights and virtual environments out of version control.
