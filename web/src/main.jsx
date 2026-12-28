import React, { useState as state, useEffect as effect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers,
  ArrowUpRight,
  ArrowRight,
  ArrowUp,
  ChartColumn,
  Files,
  FileText,
  Table2,
  History,
  FlaskConical,
  LogOut,
  Sun,
  Moon,
  Upload,
  Trash2,
  Plus,
  Download,
  Database,
  Check,
  Cpu,
  LoaderCircle,
  X,
  ChevronRight,
  ScanLine,
  MessagesSquare,
  CheckCircle2,
  BookOpen,
  FileChartColumn,
  CornerDownRight,
  RefreshCcw,
} from "lucide-react";
import "./style.css";

const menu = [
  ["Assistant", MessagesSquare],
  ["Library", Files],
  ["Analytics", ChartColumn],
  ["Reports", History],
  ["Evaluation", FlaskConical],
];
const fullName = "Enterprise Knowledge and Decision Assistant";
const num = (n) => n.toLocaleString("en-US", { maximumFractionDigits: 3 });
const dims = (t) => t?.columns.filter((x) => !t.measures.includes(x)) || [];
const stamp = (r) =>
  new Date(r.created.replace(" ", "T") + "Z").toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
async function api(path, body, method) {
  const file = body instanceof FormData;
  const resp = await fetch("/api/" + path, {
    method: method || (body ? "POST" : "GET"),
    headers: {
      "X-InsightDesk": "local",
      ...(body && !file ? { "Content-Type": "application/json" } : {}),
    },
    body: file ? body : JSON.stringify(body),
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    if (resp.status === 401) window.dispatchEvent(new Event("signedout"));
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check your input or restart the local server.",
    );
  }
  return data;
}
function Logo() {
  return (
    <div className="brand">
      <span>
        <Layers size={24} />
      </span>
      InsightDesk <b>AI</b>
    </div>
  );
}
function Wave() {
  return (
    <svg
      className="wave"
      viewBox="0 0 560 290"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      {Array.from({ length: 34 }, (_, i) => (
        <path
          key={i}
          d={
            "M -10 " +
            (178 + i * 4) +
            " C 150 " +
            (130 - i * 5) +
            " 220 " +
            (355 - i * 4) +
            " 330 " +
            (165 - i * 2) +
            " S 480 " +
            (100 + i * 6) +
            " 575 " +
            (15 + i * 6)
          }
          fill="none"
          stroke="currentColor"
          strokeWidth="1.3"
        />
      ))}
    </svg>
  );
}
function Login({ run, refresh }) {
  const [create, set] = state(!localStorage.getItem("ic-returning"));
  return (
    <div className="entry">
      <section className="cover">
        <Logo />
        <div>
          <small>LOCAL WORKSPACE</small>
          <h1>{fullName}</h1>
          <p>
            Ask a question across your files. Trace the answer to a page or a
            calculation.
          </p>
        </div>
        <Wave />
        <span className="offline">
          <Cpu size={17} /> Local processing · Ollama + SQLite
        </span>
      </section>
      <form
        className="signin"
        onSubmit={(e) => {
          e.preventDefault();
          let credentials = Object.fromEntries(new FormData(e.target));
          run(create ? "Creating your workspace" : "Signing in", async () => {
            await api("session", { ...credentials, create });
            localStorage.setItem("ic-returning", "yes");
            await refresh();
          });
        }}
      >
        <small className="signin-brand">
          <Layers size={18} aria-hidden="true" /> InsightDesk AI
        </small>
        <h2>{create ? "Create your account" : "Welcome back"}</h2>
        <p>
          {create
            ? "Set up a private workspace on this computer."
            : "Sign in to your local workspace."}
        </p>
        <label>
          Username
          <input
            autoFocus
            name="name"
            required
            minLength="3"
            maxLength="32"
            pattern="[a-zA-Z0-9_\-]{3,32}"
            title="Use letters, digits, underscores or hyphens"
            placeholder="e.g. venkat"
            autoComplete="username"
          />
        </label>
        <label>
          Password
          <input
            type="password"
            name="password"
            required
            minLength="8"
            maxLength="128"
            placeholder="At least 8 characters"
            autoComplete={create ? "new-password" : "current-password"}
          />
        </label>
        <button className="primary">
          {create ? "Create account" : "Sign in"} <ArrowRight />
        </button>
        <button className="link" type="button" onClick={() => set(!create)}>
          {create
            ? "Already registered? Sign in"
            : "First time here? Create account"}
        </button>
      </form>
    </div>
  );
}

function Chart({ data }) {
  const { points } = data;
  const peak = Math.max(...points.map((p) => Math.abs(p.value)), 0.0000001);
  const signed = points.some((p) => p.value < 0);
  return (
    <div>
      <h3>{data.title}</h3>
      <div className="bars">
        {points.map((p, i) => (
          <div key={i} className="bar">
            <span title={p.label}>{p.label}</span>
            <div className="track">
              <div
                style={{
                  background: p.value < 0 ? "#c15a44" : undefined,
                  left:
                    (signed ? 50 + Math.min(0, (p.value / peak) * 50) : 0) +
                    "%",
                  width: Math.abs(p.value / peak) * (signed ? 50 : 100) + "%",
                }}
              />
            </div>
            <b title={String(p.value)}>{num(p.value)}</b>
          </div>
        ))}
      </div>
      <details>
        <summary>View SQL and exact values</summary>
        <pre>
          {data.sql}
          {data.params.length
            ? "\nParameters: " + JSON.stringify(data.params)
            : ""}
        </pre>
        <table>
          <tbody>
            {points.map((p, i) => (
              <tr key={i}>
                <td>{p.label}</td>
                <td>{p.value}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {data.audit?.map((a, i) => (
          <div key={i}>
            <pre>
              {a.sql} {JSON.stringify(a.params)}
            </pre>
            <p>
              {a.points.map((p) => p.label + " " + num(p.value)).join(" · ")}
            </p>
          </div>
        ))}
      </details>
    </div>
  );
}
function Answer({ r, remove }) {
  return (
    <article className="card result">
      <div className="row">
        <small>
          {r.route === "both"
            ? "DATA + DOCUMENTS"
            : r.route === "data"
              ? "DATA ANALYSIS"
              : "DOCUMENT SEARCH"}
        </small>
        <aside>{stamp(r)}</aside>
      </div>
      <h2>{r.question}</h2>
      <p className="answer">{r.answer}</p>
      {r.chart && (
        <div className="calc">
          <div className="muted">
            <Table2 />
            {r.chart.file}
          </div>
          <Chart data={r.chart} />
        </div>
      )}
      {r.references?.length > 0 && (
        <section>
          <h3>Retrieved evidence</h3>
          {r.references.map((s, i) => (
            <details key={i} open={i === 0}>
              <summary>
                [{i + 1}] {s.name} · Page {s.page}
              </summary>
              <p>{s.text}</p>
            </details>
          ))}
          <p className="hint">
            Verify the answer against the passages. Retrieval does not guarantee
            support.
          </p>
        </section>
      )}
      <div className="steps">
        {r.steps.map((s, i) => (
          <span key={i}>
            {i > 0 && <ChevronRight size={13} />}
            {s}
          </span>
        ))}
      </div>
      <div className="row">
        <a className="primary" href={"/api/reports/" + r.id}>
          <Download />
          Download PDF
        </a>
        <button
          className="icon"
          onClick={() => remove(r.id)}
          title="Delete report"
        >
          <Trash2 />
        </button>
      </div>
    </article>
  );
}
function Choose({ list, id, set, all }) {
  return (
    <select
      aria-label={all ? "PDF source" : "Table source"}
      value={id || ""}
      onChange={(e) => set(Number(e.target.value))}
    >
      {all && <option value="">All PDFs</option>}
      {list.map((f) => (
        <option key={f.id} value={f.id}>
          {f.name}
        </option>
      ))}
    </select>
  );
}
function Stats({ items }) {
  return (
    <div className="stats">
      {items.map(([name, count, I]) => (
        <div key={name}>
          <i>
            <I />
          </i>
          <div>
            <aside>{name}</aside>
            <strong>{count}</strong>
          </div>
        </div>
      ))}
    </div>
  );
}
function Analytics({ table, tables, select, ask }) {
  const [measure, M] = state(table.measures[0] || ""),
    [group, G] = state(dims(table)[0] || ""),
    [op, O] = state(table.measures.length ? "SUM" : "COUNT"),
    [chart, C] = state(null),
    [error, E] = state("");
  effect(() => {
    let live = true;
    E("");
    C(null);
    api("chart/" + table.id + "?" + new URLSearchParams({ measure, group, op }))
      .then((v) => live && C(v))
      .catch((e) => live && E(e.message));
    return () => {
      live = false;
    };
  }, [measure, group, op, table.id]);
  return (
    <>
      <div className="card">
        <div className="row">
          <h3>Explore data</h3>
          <Choose list={tables} id={table.id} set={select} />
        </div>
        <div className="filters">
          <label>
            Calculation
            <select
              value={op}
              onChange={(e) => {
                O(e.target.value);
                if (!measure && e.target.value !== "COUNT")
                  M(table.measures[0]);
              }}
            >
              {["SUM", "AVG", "MAX", "MIN", "COUNT"]
                .filter((x) => x === "COUNT" || table.measures.length)
                .map((x) => (
                  <option key={x}>{x}</option>
                ))}
            </select>
          </label>
          <label>
            Measure
            <select value={measure} onChange={(e) => M(e.target.value)}>
              {op === "COUNT" && <option value="">All rows</option>}
              {table.measures.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
          <label>
            Group by
            <select value={group} onChange={(e) => G(e.target.value)}>
              <option value="">No grouping</option>
              {dims(table).map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
        </div>
        {error && <p>{error}</p>}
        {chart && (
          <>
            <Chart data={chart} />
            <p>{chart.summary}</p>
            <button
              className="primary"
              onClick={() =>
                ask(
                  (op === "COUNT" && !measure
                    ? "Row count"
                    : op + " " + measure) + (group ? " by " + group : ""),
                  "data",
                  { op, measure: measure || null, group: group || null },
                )
              }
            >
              <FileChartColumn />
              Create report
            </button>
          </>
        )}
      </div>
      <div className="card">
        <h3>First five rows</h3>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {table.columns.map((c) => (
                  <th key={c}>{c}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {table.preview.map((r, i) => (
                <tr key={i}>
                  {r.map((v, j) => (
                    <td key={j}>{v ?? "—"}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
function App() {
  const [s, S] = state(undefined),
    [page, P] = state("Assistant"),
    [error, E] = state(""),
    [busy, B] = state(""),
    [dark, D] = state(localStorage.theme === "dark");
  const [tableId, T] = state(0),
    [pdfId, F] = state(0),
    [qid, Q] = state(0),
    [text, U] = state(""),
    [mode, M] = state("auto"),
    [ai, A] = state(true),
    [scores, R] = state(null),
    [filter, L] = state("");
  const file = useRef(null);
  const reset = () => {
    S(null);
    P("Assistant");
    T(0);
    F(0);
    Q(0);
    U("");
    R(null);
    L("");
    M("auto");
    A(true);
  };
  async function refresh() {
    S(await api("state"));
  }
  effect(() => {
    window.addEventListener("signedout", reset);
    api("initial")
      .then(S)
      .catch((e) => {
        S(null);
        if (!e.message.includes("sign in")) E(e.message);
      });
    return () => window.removeEventListener("signedout", reset);
  }, []);
  effect(() => {
    document.body.className = dark ? "dark" : "";
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  async function run(title, action) {
    if (busy) return;
    E("");
    B(title);
    try {
      await action();
    } catch (e) {
      E(e.message);
    } finally {
      B("");
    }
  }
  function go(p) {
    P(p);
    E("");
    window.scrollTo(0, 0);
  }
  const feedback = (
    <>
      {busy && (
        <div className="block">
          <div role="status">
            <LoaderCircle />
            {busy}…
          </div>
        </div>
      )}
      {error && (
        <div className="error" role="alert">
          {error}
          <button onClick={() => E("")}>
            <X />
          </button>
        </div>
      )}
    </>
  );
  if (!s)
    return (
      <>
        {s === null && <Login run={run} refresh={refresh} />}
        {feedback}
      </>
    );
  const { files, models, history } = s;
  const tables = files.filter((f) => f.kind === "table"),
    pdfs = files.filter((f) => f.kind === "pdf");
  const table = tables.find((t) => t.id === tableId) || tables[0],
    pdf = pdfs.find((t) => t.id === pdfId);
  const current = history.find((h) => h.id === qid);
  const demo =
    table?.name === "Branch sales.csv" &&
    pdfs.some((f) => f.name === "Operating review.pdf") &&
    (!pdf || pdf.name === "Operating review.pdf");
  function ask(question, route = mode, selection) {
    if (!question.trim()) return;
    run("Analyzing your sources", async () => {
      const { id } = await api("ask", {
        question,
        selection,
        mode: route,
        ai,
        table: table?.id,
        pdf: pdf?.id,
      });
      await refresh();
      Q(id);
      U("");
      go("Assistant");
    });
  }
  function load() {
    run("Indexing example files", async () => {
      await api("demo", {});
      let next = await api("state");
      S(next);
      T(next.files.find((x) => x.name === "Branch sales.csv")?.id);
      F(next.files.find((x) => x.name === "Operating review.pdf")?.id);
      M("auto");
      Q(0);
      go("Assistant");
    });
  }
  function show(r) {
    Q(r.id);
    go("Assistant");
  }
  function remove(id) {
    if (confirm("Delete this saved report?"))
      run("Removing report", async () => {
        await api("history/" + id, undefined, "DELETE");
        await refresh();
        Q(0);
      });
  }
  function upload(e) {
    let list = Array.from(e.target.files);
    e.target.value = "";
    run("Indexing files", async () => {
      try {
        for (const f of list) {
          let form = new FormData();
          form.append("file", f);
          await api("files", form);
        }
      } finally {
        await refresh();
        T(0);
        F(0);
        Q(0);
        go("Library");
      }
    });
  }
  const empty = (
    <article className="card empty">
      <div className="art">
        <Wave />
        <Layers size={48} />
      </div>
      <h2>Start with a business question</h2>
      <p>
        Explore six months of fictional sales in INR and a four-page operating
        review. Or add your own files.
      </p>
      <div className="actions">
        <button className="primary" onClick={load}>
          <Database />
          Load sample workspace
        </button>
        <button className="outline" onClick={() => file.current.click()}>
          <Upload />
          Upload files
        </button>
      </div>
    </article>
  );
  const suggestions = demo
    ? [
        "Compare Q1 and Q2 revenue and explain the change",
        "Revenue by region",
        "When must I submit travel receipts?",
      ]
    : [
        table &&
          (table.measures[0] ? "Total " + table.measures[0] : "Row count") +
            (dims(table)[0] ? " by " + dims(table)[0] : ""),
        table && "Row count",
      ].filter(Boolean);
  const recent = (list) => (
    <div className="list">
      {list.map((r) => (
        <button key={r.id} onClick={() => show(r)}>
          <i>
            <FileChartColumn />
          </i>
          <div>
            {r.question}
            <aside>{stamp(r)}</aside>
          </div>
          <ChevronRight />
        </button>
      ))}
      {!list.length && <p>No matching reports yet.</p>}
    </div>
  );
  return (
    <div className="shell">
      <nav>
        <Logo />
        <p>{fullName}</p>
        <small>WORKSPACE</small>
        {menu.map(([name, I]) => (
          <button
            key={name}
            className={page === name ? "active" : ""}
            onClick={() => go(name)}
          >
            <I />
            {name}
          </button>
        ))}
        <div className="bottom">
          <div className="engine">
            <div className="row">
              <Cpu />
              Local models
              <button
                className="icon"
                title="Refresh model status"
                onClick={() => run("Checking Ollama", refresh)}
              >
                <RefreshCcw />
              </button>
            </div>
            <aside>
              <em className={models.chat ? "ready" : ""} />
              Llama 3.2 · 1B
            </aside>
            <aside>
              <em className={models.embed ? "ready" : ""} />
              All-MiniLM
            </aside>
            {(!models.embed || !models.chat) && (
              <p>
                Start Ollama and install both models. Amber means unavailable.
              </p>
            )}
          </div>
          <button
            className="account"
            onClick={() =>
              run("Signing out", async () => {
                await api("session", undefined, "DELETE");
                reset();
              })
            }
            title="Sign out"
          >
            <i>{s.name[0].toUpperCase()}</i>
            <span>{s.name}</span>
            <LogOut />
          </button>
        </div>
      </nav>
      <main>
        <header>
          <b>{page}</b>
          <div className="actions">
            <button
              className="icon"
              title="Change theme"
              onClick={() => D(!dark)}
            >
              {dark ? <Sun /> : <Moon />}
            </button>
            <button className="primary" onClick={() => file.current.click()}>
              <Upload />
              Add files
            </button>
            <input
              ref={file}
              type="file"
              accept=".pdf,.csv,.xlsx"
              multiple
              onChange={upload}
              hidden
            />
          </div>
        </header>
        <div className="content">
          {page === "Assistant" && (
            <>
              <div className="row">
                <h1>{current ? "Decision report" : "Ask your workspace"}</h1>
                {current && (
                  <button
                    className="outline"
                    onClick={() => {
                      Q(0);
                      U("");
                    }}
                  >
                    <Plus />
                    New question
                  </button>
                )}
              </div>
              {!current && (
                <Stats
                  items={[
                    ["Documents", pdfs.length, BookOpen],
                    ["Tables", tables.length, Table2],
                    ["Saved reports", history.length, FileChartColumn],
                  ]}
                />
              )}
              {current && <Answer r={current} remove={remove} />}
              {!files.length ? (
                empty
              ) : (
                <>
                  <article className="card query">
                    <div className="row">
                      <small>QUESTION</small>
                      <label className="toggle">
                        <input
                          type="checkbox"
                          checked={ai}
                          onChange={(e) => A(e.target.checked)}
                        />
                        Use Ollama
                      </label>
                    </div>
                    <textarea
                      rows="3"
                      maxLength="500"
                      value={text}
                      onChange={(e) => U(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && !e.shiftKey) {
                          e.preventDefault();
                          ask(text);
                        }
                      }}
                      placeholder="Ask about a document, a metric or both…"
                    />
                    <div className="actions">
                      <select
                        aria-label="Source mode"
                        value={mode}
                        onChange={(e) => M(e.target.value)}
                      >
                        <option value="auto">Auto</option>
                        <option value="data">Data</option>
                        <option value="docs">Documents</option>
                        <option value="both">Both</option>
                      </select>
                      {table && mode !== "docs" && (
                        <Choose list={tables} id={table.id} set={T} />
                      )}
                      {!!pdfs.length && mode !== "data" && (
                        <Choose list={pdfs} id={pdf?.id} set={F} all />
                      )}
                      <button
                        className="primary"
                        disabled={!text.trim()}
                        onClick={() => ask(text)}
                      >
                        Ask <ArrowUp />
                      </button>
                    </div>
                  </article>
                  <p className="hint">
                    Questions are independent.{" "}
                    {ai
                      ? "Unavailable models fall back to keyword search or source excerpts."
                      : "Using SQL and keyword search only."}
                  </p>
                  {table && (
                    <details>
                      <summary>How to ask about {table.name}</summary>
                      <p>
                        Ask for one total, average, minimum, maximum or row
                        count. Group by a text column and use exact category
                        values. Review the generated SQL for filters.
                      </p>
                      <p>
                        Numeric fields · {table.measures.join(", ") || "None"}
                        <br />
                        Text fields · {dims(table).join(", ") || "None"}
                      </p>
                    </details>
                  )}
                  {!current && suggestions.length > 0 && (
                    <section>
                      <h3>
                        {demo
                          ? "Try the sample data · INR"
                          : "Suggested questions"}
                      </h3>
                      <div className="list">
                        {suggestions.map((q) => (
                          <button key={q} onClick={() => ask(q, "auto")}>
                            <CornerDownRight />
                            {q}
                            <ArrowUpRight />
                          </button>
                        ))}
                      </div>
                    </section>
                  )}
                </>
              )}
              {!current && history.length > 0 && (
                <section>
                  <h3>Recent reports</h3>
                  {recent(history.slice(0, 3))}
                </section>
              )}
            </>
          )}
          {page === "Library" && (
            <>
              <div className="row">
                <h1>Source library</h1>
                <button className="outline" onClick={load}>
                  Load sample
                </button>
              </div>
              <p>
                Text PDFs, UTF-8 CSV or XLSX first sheet · 10 MB per file ·{" "}
                {files.length} of 15 files
              </p>
              {files.map((f) => (
                <article className="card" key={f.id}>
                  <div className="row">
                    <h3>{f.name}</h3>
                    <button
                      className="icon"
                      title="Remove file"
                      onClick={() => {
                        if (
                          confirm(
                            "Remove file? Saved reports keep their own excerpts until you delete the reports.",
                          )
                        )
                          run("Removing", async () => {
                            await api("files/" + f.id, undefined, "DELETE");
                            await refresh();
                          });
                      }}
                    >
                      <Trash2 />
                    </button>
                  </div>
                  <p>
                    {f.kind === "table"
                      ? num(f.count) + " rows · " + f.columns.join(", ")
                      : f.pages +
                        " pages · " +
                        f.count +
                        " chunks · " +
                        (f.embedded
                          ? "Vectors ready"
                          : "Keyword only. Re-upload after starting Ollama to embed.")}
                  </p>
                  <button
                    className="link"
                    onClick={() => {
                      Q(0);
                      if (f.kind === "pdf") {
                        F(f.id);
                        M("docs");
                        go("Assistant");
                      } else {
                        T(f.id);
                        go("Analytics");
                      }
                    }}
                  >
                    {f.kind === "pdf" ? "Ask this document" : "Explore table"}
                    <ArrowRight />
                  </button>
                </article>
              ))}
              {!files.length && empty}
            </>
          )}
          {page === "Analytics" && (
            <>
              <h1>Analytics</h1>
              {table ? (
                <Analytics
                  key={table.id}
                  table={table}
                  tables={tables}
                  select={T}
                  ask={ask}
                />
              ) : (
                empty
              )}
            </>
          )}
          {page === "Reports" && (
            <>
              <h1>Saved reports</h1>
              <p>
                The most recent 50 questions and their evidence. Open a report
                to export or delete it.
              </p>
              <input
                className="filter"
                value={filter}
                placeholder="Search questions…"
                onChange={(e) => L(e.target.value)}
              />
              {recent(
                history.filter((r) =>
                  r.question.toLowerCase().includes(filter.toLowerCase()),
                ),
              )}
            </>
          )}
          {page === "Evaluation" && (
            <>
              <h1>Evaluation</h1>
              <div className="card">
                <h3>Test the local workflow</h3>
                <p>
                  Check SQL values, top-ranked pages, missing evidence and two
                  generated phrases on the bundled samples. A phrase match alone
                  cannot verify the entire answer. This can take several minutes
                  on a CPU.
                </p>
                <button
                  className="primary"
                  onClick={() =>
                    run("Running sample checks", async () =>
                      R(await api("evaluate", {})),
                    )
                  }
                >
                  <FlaskConical />
                  Run checks
                </button>
              </div>
              {scores && (
                <>
                  <Stats
                    items={[
                      [
                        "Passed",
                        scores.filter((x) => x.passed).length,
                        CheckCircle2,
                      ],
                      [
                        "Failed",
                        scores.filter((x) => x.passed === false).length,
                        X,
                      ],
                      [
                        "Skipped",
                        scores.filter((x) => x.passed === null).length,
                        ScanLine,
                      ],
                    ]}
                  />
                  {scores.map((x, i) => (
                    <div className="card" key={i}>
                      <small>
                        {x.passed === null
                          ? "SKIPPED"
                          : x.passed
                            ? "PASSED"
                            : "FAILED"}{" "}
                        · {x.kind}
                      </small>
                      <h3>{x.question}</h3>
                      <p>
                        Expected · {x.expected}
                        <br />
                        Observed · {x.actual}
                      </p>
                    </div>
                  ))}
                </>
              )}
            </>
          )}
        </div>
      </main>
      {feedback}
    </div>
  );
}
createRoot(document.querySelector("#root")).render(<App />);
