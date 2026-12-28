# IntelliCore AI – Enterprise Knowledge and Decision Assistant

A local portfolio project that answers questions about text PDFs and spreadsheets, shows the supporting calculations and exports a decision report. The fictional demo covers six months of branch operations in India. You can run it alongside Lite. It uses a different folder, database and port.

## Run on Windows in VS Code

1. Right-click the ZIP and choose **Extract All**. Use a new folder such as `C:\Projects\IntelliCore-AI`. Choose a folder outside OneDrive if you want to avoid syncing the local database. The extracted folder directly contains Start.cmd and app.py.
2. Start Ollama. If you already completed the Lite project, use the same two models. In PowerShell run `ollama list`. Only run the following downloads for missing models.

   ```powershell
   ollama pull llama3.2:1b
   ollama pull all-minilm
   ```

3. In VS Code choose **File → Open Folder** and select the extracted folder. Open **Terminal → New Terminal** and run the following.

   ```powershell
   .\Start.cmd
   ```

   Alternatively double-click Start.cmd in File Explorer. Leave the terminal open. The first run installs Python packages in a private virtual environment. Use 64-bit Python 3.12 if possible. No npm build, cloud credentials or database installation is needed. Python 3.11–3.14 is allowed by the launcher. This version was tested under Python 3.12 on Linux.

4. Visit [the dashboard](http://127.0.0.1:8770). Choose **Create account**. Make a new local username and password. No external account or password reset service is connected.
5. Choose **Load sample workspace**. Check the two model indicators on the left. Green indicates an installed model. Amber indicates that the service or model is unavailable. Toggle **Use Ollama** off for SQL and keyword excerpts without inference. The upload process still tries to index PDFs when the embedding model is available.
6. Stop the server with Ctrl+C. Use the same launcher next time. The database remains in this folder.

## Five-minute demo

Choose the first suggested question, **Compare Q1 and Q2 revenue and explain the change**. Check the numbers before interpreting the text.

| Sales in INR | Q1 | Q2 | Change |
|---|---:|---:|---:|
| South | 285,000 | 225,000 | −60,000 |
| North | 160,000 | 168,000 | +8,000 |
| West | 205,000 | 197,000 | −8,000 |
| East | 190,000 | 202,000 | +12,000 |
| **All regions** | **840,000** | **792,000** | **−48,000** |

The overall change is −48,000 ÷ 840,000 × 100 = −5.71%. The largest movement was in the South. Page 1 of the review mentions delivery delays and missed orders. It does not measure how much of the decline came from those events. A useful next step would be to compare daily inventory shortages with order cancellations.

- Expand **View SQL and exact values** to inspect the regional queries. Open the cited page excerpt and choose **Download PDF**.
- Ask **When must I submit travel receipts?** The expected answer is within 14 days of returning, on page 3.
- Ask **What dental insurance is offered?** The sample provides no matching passage.
- Open **Analytics**, choose SUM, Revenue and Region, and create a report. Compare it with **Total revenue for South in Q2** (225,000).
- Open **Library** and add the included Sales workbook.xlsx to try the Excel path. The workbook is an alternative copy of the CSV. Choose one at a time.
- Open **Reports** to search and export previous results. Each question stands alone. Repeat file names or column names when needed.

## Use your own data

Use **Add files** to import trusted documents. Select a specific PDF or all PDFs, and one spreadsheet. **Auto** identifies numeric columns and simple explanation requests. **Documents**, **Data** and **Both** force a route. Pick **Documents** for questions that happen to include a column name.

| Input | Scope |
|---|---|
| PDF | Selectable English text, up to 60 pages and 350 overlapping chunks. No OCR, password-protected files or layout reconstruction. |
| Spreadsheet | UTF-8 CSV with a comma separator or first worksheet of XLSX, 10,000 data rows and 30 columns maximum. Use unique headers. Formulas require cached results. |
| Storage | 10 MB per file, 15 files per account, latest 50 reports. Keep the data folder private. |

Use plain numbers without currency symbols or thousands separators. Nonempty cells must all be numeric for a column to be a measure. Dates work best as ISO text such as 2026-04. Text categories are ordered alphabetically. Enter one measure, a simple aggregate and optionally a group and exact category values. Examples include “Average Cost by Region”, “Maximum Orders for North”, “Row count by Month”. COUNT with a measure counts nonblank values. Grouping is limited to 100 results. The English parser uses rules. It may miss conditions or interpret an ambiguous question differently than you intended. Verify the SQL and bound values. Use Analytics for explicit choices. Joins, arbitrary SQL, predictive forecasts and causal conclusions are outside this version.

## How the Python code works

1. **app.py** starts FastAPI. A browser request carries a local session cookie. The server checks the account before selecting files or answers. Parsed text, vectors, table rows and saved reports go into SQLite.
2. **reasoning.py → document** reads PDF pages, creates overlapping passages and sends batches to all-minilm for embedding. The app releases model memory after the last batch. Short documents are easier on 8 GB RAM.
3. **reasoning.py → decide** picks a route. LangGraph runs a bounded workflow with calculation, investigation, retrieval and report steps. The routing uses Python rules. The LLM cannot run SQL, edit files or take external actions.
4. **analytics.py → plan and run** turn a question into a small list of approved operations. Python constructs SQL using known columns and bound parameters. SQLite calculates against one temporary table in query-only mode after loading it. For combined two-period sums with a Region column and matching region sets, **breakdown** checks which region changed most in absolute terms and focuses the search there.
5. **reasoning.py → retrieve and generate** compare word overlap and cosine similarity, then send up to three matching excerpts to local Llama. The UI shows retrieved text even when the model is uncertain. Literal matches can get a source number. Combined answers fall back to an excerpt when the generated text cannot be matched. These checks do not guarantee factual correctness.
6. **reports.py** turns one saved snapshot into a PDF. **web/src** contains editable React code. **web/dist** is already built. If you edit React, run `npm ci` then `npm run build` in the web folder and refresh the page.
7. **evaluate.py** uses only the packaged samples. **sample_data.py** rebuilds the fictional CSV, workbook and PDF.

## Test the installation

In **Evaluation** choose **Run checks**. It checks three SQL outputs, three top pages, one unsupported question and two expected LLM phrases. If generation is unavailable, those phrase checks are skipped. A correct phrase is a limited signal. It cannot establish general accuracy.

From PowerShell in the project folder after setup, run the following.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe evaluate.py
```

The first command uses temporary test data without model calls. The second runs the sample evaluation. You can add new cases and expected values in evaluate.py.

## Troubleshooting

- **Start.cmd not recognized** — Open the folder containing app.py. To find the script, run `Get-ChildItem -Recurse -Filter Start.cmd` inside the extracted directory.
- **Python launcher error** — With Python 3.12 installed, run `py -3.12 -m venv .venv` in a fresh extracted folder, then rerun Start.cmd.
- **Empty model indicators** — Open Ollama, check `ollama list`, then click the refresh icon. PDFs indexed without embeddings must be removed and uploaded again to build vectors.
- **Slow responses** — Close unused programs. Try a short PDF or disable Use Ollama. Models run sequentially and reload between calls, trading speed for lower memory use. CPU performance varies.
- **Browser did not open** — Wait for Uvicorn to start and go to http://127.0.0.1:8770. If the port is occupied, close the older instance first.
- **Missing answer** — Use the exact terms in a PDF, choose Documents mode and inspect the retrieved text. Scans require OCR before upload.

## Local use and privacy

This is a single-machine learning project. Keep the server bound to localhost. Use fictional or non-sensitive data. Registration is open locally. The database is not encrypted and anyone with disk access can read its contents. Deleting a source leaves prior report snapshots intact. Remove those reports separately. Do not commit the data folder, passwords or private screenshots to GitHub. Public deployment requires further work on access controls, file isolation, rate limits, storage and privacy. Browser dependencies are acknowledged in web/THIRD_PARTY_NOTICES.txt. Models are installed separately and retain their own licenses.
