import { useCallback, useEffect, useMemo, useState } from "react";
import heroImage from "./assets/hero.png";
import "./App.css";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");
const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: "grid" },
  { id: "files", label: "Files", icon: "files" },
  { id: "explorer", label: "ChromaDB", icon: "database" },
  { id: "ask", label: "Ask & retrieve", icon: "sparkles" },
  { id: "patch", label: "Patch loop", icon: "git" },
];
const EVENT_NAMES = [
  "file.indexed",
  "file.index_failed",
  "file.deleted",
  "workspace.sync_started",
  "workspace.sync_completed",
  "watcher.started",
  "watcher.stopped",
  "context.retrieved",
  "symbol.resolved",
  "session.deleted",
  "ask.started",
  "ask.completed",
  "ask.failed",
  "ask_stream.started",
  "ask_stream.completed",
  "ask_stream.failed",
  "patch.started",
  "patch.attempt_started",
  "patch.generated",
  "patch.sanity_check_passed",
  "patch.applied",
  "patch.validation_passed",
  "patch.completed",
  "patch.validation_failed",
  "patch.attempt_failed",
  "patch.failed",
];

function Icon({ name, size = 18, className = "" }) {
  const paths = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
    files: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6M8 13h8M8 17h8" /></>,
    database: <><ellipse cx="12" cy="5" rx="9" ry="3" /><path d="M3 5v14a9 3 0 0 0 18 0V5M3 12a9 3 0 0 0 18 0" /></>,
    sparkles: <><path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z" /><path d="m19 14 .9 2.1L22 17l-2.1.9L19 20l-.9-2.1L16 17l2.1-.9L19 14ZM5 3l.7 1.3L7 5l-1.3.7L5 7l-.7-1.3L3 5l1.3-.7L5 3Z" /></>,
    git: <><circle cx="6" cy="5" r="2" /><circle cx="18" cy="5" r="2" /><circle cx="6" cy="19" r="2" /><path d="M6 7v10M18 7a6 6 0 0 1-6 6H6" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
    folder: <><path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z" /></>,
    chevron: <path d="m9 18 6-6-6-6" />,
    down: <path d="m7 10 5 5 5-5" />,
    arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
    refresh: <><path d="M20 7v5h-5M4 17v-5h5" /><path d="M5.5 9A7 7 0 0 1 18 6l2 6M4 12l2 6a7 7 0 0 0 12.5-3" /></>,
    activity: <><path d="M3 12h4l3-9 4 18 3-9h4" /></>,
    check: <path d="m5 12 4 4L19 6" />,
    plus: <><path d="M12 5v14M5 12h14" /></>,
    close: <><path d="m18 6-12 12M6 6l12 12" /></>,
    code: <><path d="m8 17-5-5 5-5M16 7l5 5-5 5M14 4l-4 16" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    alert: <><path d="M10.3 3.9 2.6 17.2A2 2 0 0 0 4.3 20h15.4a2 2 0 0 0 1.7-2.8L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4M12 17h.01" /></>,
  };
  return (
    <svg aria-hidden="true" className={className} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
      {paths[name] || paths.code}
    </svg>
  );
}

async function apiRequest(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
  } catch (error) {
    throw new Error(`Could not reach the local API: ${error.message}`);
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error(`The API returned an invalid response (${response.status}).`);
  }
  if (!response.ok) {
    const detail = payload?.detail || payload?.message || response.statusText;
    throw new Error(`${response.status}: ${detail}`);
  }
  return payload;
}

function normalizeChunks(payload) {
  if (Array.isArray(payload)) return payload;
  const ids = payload?.ids || [];
  const documents = payload?.documents || [];
  const metadatas = payload?.metadatas || [];
  return ids.map((id, index) => ({
    id,
    content: documents[index] || "",
    metadata: metadatas[index] || {},
  }));
}

function chunkFilePath(chunk) {
  return chunk.metadata?.file_path || chunk.file_path || "Unknown file";
}

function displayPath(path) {
  return path.replaceAll("\\", "/").split("/").filter(Boolean).slice(-3).join("/");
}

function timeLabel(value) {
  return new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" }).format(value);
}

function eventTitle(item) {
  const labels = {
    "file.indexed": "File indexed",
    "file.index_failed": "File indexing failed",
    "file.deleted": "File removed from index",
    "workspace.sync_started": "Workspace synchronization started",
    "workspace.sync_completed": "Workspace synchronized",
    "watcher.started": "File watcher started",
    "watcher.stopped": "File watcher stopped",
    "context.retrieved": "Context retrieved",
    "symbol.resolved": "Symbol lookup completed",
    "session.deleted": "Conversation deleted",
    "ask.started": "Answer generation started",
    "ask.completed": "Answer generated",
    "ask.failed": "Question failed",
    "ask_stream.started": "Streaming answer started",
    "ask_stream.completed": "Streaming answer completed",
    "ask_stream.failed": "Streaming answer failed",
    "patch.started": "Patch loop started",
    "patch.attempt_started": "Patch attempt started",
    "patch.generated": "Patch generated",
    "patch.sanity_check_passed": "Patch checks passed",
    "patch.applied": "Patch applied",
    "patch.validation_passed": "Validation passed",
    "patch.completed": "Patch completed",
    "patch.validation_failed": "Validation failed · rolled back",
    "patch.attempt_failed": "Patch attempt failed",
    "patch.failed": "Patch loop failed",
  };
  return labels[item.event] || item.event;
}

function eventDescription(item) {
  const data = item.data || {};
  if (data.path) return displayPath(data.path);
  if (data.workspace) return `Workspace · ${data.workspace}`;
  if (data.session_id) return `Session · ${data.session_id.slice(0, 8)}`;
  if (Array.isArray(data.files) && data.files.length) return `${data.files.length} file${data.files.length === 1 ? "" : "s"}`;
  if (typeof data.chunks === "number") return `${data.chunks} chunk${data.chunks === 1 ? "" : "s"}`;
  if (typeof data.matches === "number") return `${data.matches} match${data.matches === 1 ? "" : "es"}`;
  if (typeof data.retrieved_chunks === "number") return `${data.retrieved_chunks} source chunk${data.retrieved_chunks === 1 ? "" : "s"}`;
  return item.source.toUpperCase();
}

function Sidebar({ page, setPage, workspace, watching, onChooseWorkspace, apiState }) {
  return (
    <aside className="sidebar">
      <a className="brand" href="#" onClick={(event) => { event.preventDefault(); setPage("overview"); }}>
        <span className="brand-mark"><img src={heroImage} alt="" /></span>
        <span className="brand-name">inception<span>of context</span></span>
      </a>

      <div className="side-label">YOUR WORKSPACE</div>
      <button className="workspace-switch" onClick={onChooseWorkspace} title="Choose a local workspace">
        <span className="workspace-symbol"><Icon name="folder" size={17} /></span>
        <span className="workspace-name">{workspace || "Select workspace"}</span>
        <Icon name="down" size={15} />
      </button>

      <div className="side-label nav-label">WORKBENCH</div>
      <nav className="side-nav" aria-label="Main navigation">
        {NAV_ITEMS.map((item) => (
          <button key={item.id} className={`nav-link ${page === item.id ? "selected" : ""}`} onClick={() => setPage(item.id)}>
            <Icon name={item.icon} size={18} />
            <span>{item.label}</span>
            {item.id === "ask" && <span className="nav-shortcut">⌘ K</span>}
          </button>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="local-card">
          <span className={`connection-indicator ${apiState}`} />
          <span className="connection-copy">
            <strong>{apiState === "online" ? "Local API connected" : apiState === "checking" ? "Connecting to API" : "API disconnected"}</strong>
            <span>{watching ? "Workspace watcher active" : "Local-first · private"}</span>
          </span>
          <span className={`connection-status ${apiState}`}>{apiState === "online" ? "LIVE" : apiState === "checking" ? "…" : "OFF"}</span>
        </div>
        <div className="sidebar-meta"><span>INCEPTION OF CONTEXT</span><span>v1.1</span></div>
      </div>
    </aside>
  );
}

function PageTitle({ eyebrow, title, description, action }) {
  return (
    <div className="page-title">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action}
    </div>
  );
}

function MetricCard({ label, value, note, icon, tone = "" }) {
  return (
    <article className="metric-card">
      <div className="metric-top"><span>{label}</span><span className={`metric-icon ${tone}`}><Icon name={icon} size={17} /></span></div>
      <strong className="metric-value">{value}</strong>
      <span className="metric-note">{note}</span>
    </article>
  );
}

function PanelHeading({ title, description, action }) {
  return <div className="panel-heading"><div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</div>;
}

function WorkspacePicker({ open, onClose, onSelect, busy }) {
  const [path, setPath] = useState("");
  const [directories, setDirectories] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadDirectories = useCallback(async (nextPath) => {
    setLoading(true);
    setError("");
    try {
      const query = nextPath ? `?path=${encodeURIComponent(nextPath)}` : "";
      const result = await apiRequest(`/workspace/directories${query}`);
      setPath(result.current_path || "");
      setDirectories(result.directories || []);
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open) loadDirectories("");
  }, [open, loadDirectories]);

  if (!open) return null;
  const parentPath = path.includes("/") ? path.slice(0, path.lastIndexOf("/")) : "";

  return (
    <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section className="workspace-modal" role="dialog" aria-modal="true" aria-labelledby="workspace-modal-title">
        <div className="modal-header">
          <div><span className="eyebrow">LOCAL DIRECTORY</span><h2 id="workspace-modal-title">Choose a workspace</h2></div>
          <button className="icon-button" onClick={onClose} aria-label="Close"><Icon name="close" /></button>
        </div>
        <p className="modal-description">Select a folder under the configured workspace root to index and watch.</p>
        <div className="directory-breadcrumb"><Icon name="folder" size={16} /><span>/workspaces</span>{path && <><span>/</span><span>{path}</span></>}</div>
        {error && <div className="inline-error"><Icon name="alert" size={16} />{error}</div>}
        <div className="directory-list">
          {path && <button className="directory-row" onClick={() => loadDirectories(parentPath)}><span className="directory-icon">↰</span><span>Parent folder</span></button>}
          {loading ? <div className="list-placeholder">Loading directories…</div> : directories.length ? directories.map((directory) => (
            <button key={directory.path} className="directory-row" onClick={() => loadDirectories(directory.path)}>
              <span className="directory-icon"><Icon name="folder" size={16} /></span><span>{directory.name}</span><Icon name="chevron" size={15} />
            </button>
          )) : !error && <div className="list-placeholder">No subfolders in this location.</div>}
        </div>
        <div className="modal-actions">
          <span>Current selection: <strong>{path || "workspace root"}</strong></span>
          <button className="button button-primary" disabled={busy || loading} onClick={() => onSelect(path)}>
            {busy ? "Indexing…" : "Use this workspace"} <Icon name="arrow" size={15} />
          </button>
        </div>
      </section>
    </div>
  );
}

function Overview({ stats, files, chunks, workspace, watching, activity, errors, eventError, onRefresh, refreshing, onChooseWorkspace }) {
  const chunksByFile = useMemo(() => {
    const counts = new Map();
    chunks.forEach((chunk) => counts.set(chunkFilePath(chunk), (counts.get(chunkFilePath(chunk)) || 0) + 1));
    return [...counts.entries()].sort((first, second) => second[1] - first[1]);
  }, [chunks]);
  const chunkTotal = stats?.total_chunks ?? chunks.length;
  const fileTotal = stats?.total_files ?? files.length;

  return (
    <>
      <PageTitle
        eyebrow="WORKBENCH / OVERVIEW"
        title="Your code, in context."
        description="A live view of your local code intelligence system."
        action={<button className="button button-secondary" onClick={onRefresh} disabled={refreshing}><Icon name="refresh" size={16} className={refreshing ? "spin" : ""} /> Refresh data</button>}
      />
      {Object.values(errors).some(Boolean) && <div className="notice notice-error"><Icon name="alert" size={17} /><div><strong>Some local data could not be loaded</strong><span>{Object.values(errors).filter(Boolean).join(" · ")}</span></div></div>}
      {eventError && <div className="notice notice-warning"><Icon name="activity" size={17} /><div><strong>{eventError.title}</strong><span>{eventError.message}</span></div></div>}

      <div className="metric-grid">
        <MetricCard label="Indexed files" value={fileTotal.toLocaleString()} note="Python files in this index" icon="files" tone="violet" />
        <MetricCard label="Code chunks" value={chunkTotal.toLocaleString()} note="Logical code blocks" icon="database" tone="blue" />
        <MetricCard label="Embedding model" value="MiniLM" note="Runs locally · sentence-transformers" icon="sparkles" tone="pink" />
        <MetricCard label="LLM runtime" value="Ollama" note="Local model · configured on the API" icon="code" tone="green" />
      </div>

      <div className="overview-grid">
        <section className="panel workspace-panel">
          <PanelHeading title="Active workspace" description="The codebase currently being indexed." action={<button className="text-button" onClick={onChooseWorkspace}>Change <Icon name="arrow" size={13} /></button>} />
          <div className="workspace-detail">
            <span className="workspace-detail-icon"><Icon name="folder" size={20} /></span>
            <div className="workspace-detail-copy"><strong>{workspace || "No workspace selected"}</strong><span>{workspace ? displayPath(workspace) : "Choose a directory to start indexing."}</span></div>
            <span className={`watcher-pill ${watching ? "active" : ""}`}><span />{watching ? "WATCHING" : "IDLE"}</span>
          </div>
          <div className="model-details">
            <div><span>INDEX STATE</span><strong>{workspace ? "Local index" : "Waiting for workspace"}</strong></div>
            <div><span>DATA STORAGE</span><strong>ChromaDB · persistent</strong></div>
            <div><span>PRIVACY</span><strong><span className="privacy-dot" />Local only</strong></div>
          </div>
        </section>

        <section className="panel activity-panel">
          <PanelHeading title="System activity" description="Recent events from indexing, retrieval, and patching." action={<span className="live-label"><span />LIVE</span>} />
          {activity.length ? <div className="activity-list">
            {activity.slice(0, 5).map((item) => <div className="activity-row" key={item.id}><span className={`activity-icon ${item.source}`}><Icon name={item.source === "p3" ? "git" : item.source === "p2" ? "sparkles" : "check"} size={14} /></span><div><strong>{eventTitle(item)}</strong><span>{eventDescription(item)}</span></div><time>{timeLabel(new Date(item.timestamp))}</time></div>)}
          </div> : <div className="activity-empty"><span className="activity-empty-icon"><Icon name="activity" size={20} /></span><strong>No recent events</strong><span>{watching ? "P1, P2, and P3 activity will appear here." : "Select a workspace or run a query to begin."}</span></div>}
        </section>
      </div>

      <section className="panel files-summary">
        <PanelHeading title="Chunks by file" description="Logical code units currently stored in the index." action={<span className="subtle-count">{chunksByFile.length} files</span>} />
        {chunksByFile.length ? <div className="file-breakdown">
          {chunksByFile.slice(0, 7).map(([file, count]) => (
            <div className="breakdown-row" key={file}><span className="file-type-icon"><Icon name="code" size={15} /></span><span className="breakdown-name" title={file}>{displayPath(file)}</span><div className="bar-track"><span style={{ width: `${Math.max(4, (count / Math.max(...chunksByFile.map((entry) => entry[1]))) * 100)}%` }} /></div><strong>{count} <span>{count === 1 ? "chunk" : "chunks"}</span></strong></div>
          ))}
        </div> : <div className="list-placeholder">{errors.chunks || "Indexed chunks will appear here after a workspace is selected."}</div>}
      </section>
    </>
  );
}

function FilesPage({ files, chunks }) {
  const [query, setQuery] = useState("");
  const [selectedFile, setSelectedFile] = useState("");
  const filteredFiles = useMemo(() => files.filter((file) => file.toLowerCase().includes(query.toLowerCase())), [files, query]);
  const activeFile = filteredFiles.includes(selectedFile) ? selectedFile : filteredFiles[0] || "";
  const fileChunks = useMemo(() => chunks
    .filter((chunk) => chunkFilePath(chunk) === activeFile)
    .sort((a, b) => (a.metadata?.start_line || 0) - (b.metadata?.start_line || 0)), [activeFile, chunks]);

  return (
    <>
      <PageTitle eyebrow="WORKBENCH / FILES" title="Browse your codebase." description="Explore indexed source files and their logical code chunks." />
      <div className="file-browser panel">
        <aside className="file-tree">
          <div className="file-tree-heading"><strong>INDEXED FILES</strong><span>{files.length}</span></div>
          <label className="search-field file-search"><Icon name="search" size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter files…" /></label>
          <div className="file-tree-list">
            {filteredFiles.map((file) => <button key={file} className={`file-tree-item ${file === activeFile ? "active" : ""}`} onClick={() => setSelectedFile(file)}><Icon name="code" size={15} /><span title={file}>{displayPath(file)}</span><small>{chunks.filter((chunk) => chunkFilePath(chunk) === file).length}</small></button>)}
            {!filteredFiles.length && <div className="list-placeholder">{files.length ? "No files match your search." : "No indexed files yet."}</div>}
          </div>
        </aside>
        <div className="file-content">
          {activeFile ? <>
            <div className="file-content-header"><div><div className="file-path-label"><span>WORKSPACE</span><Icon name="chevron" size={13} /><strong title={activeFile}>{activeFile}</strong></div><p>{fileChunks.length} logical {fileChunks.length === 1 ? "chunk" : "chunks"} · boundaries follow code symbols</p></div><span className="language-badge">PYTHON</span></div>
            {fileChunks.length ? <div className="source-chunks">
              {fileChunks.map((chunk, index) => <article className="source-chunk" key={chunk.id || `${activeFile}-${index}`}>
                <div className="chunk-header"><span className="chunk-marker"><Icon name="chevron" size={13} /></span><span className="chunk-symbol">{chunk.metadata?.name || "Code block"}</span><span className="chunk-type">{(chunk.metadata?.type || "symbol").replace("Def", "").toLowerCase()}</span><span className="chunk-lines">L{chunk.metadata?.start_line ?? "?"}–{chunk.metadata?.end_line ?? "?"}</span></div>
                <pre><code>{chunk.content}</code></pre>
              </article>)}
            </div> : <div className="empty-file"><Icon name="files" size={22} /><strong>No logical chunks found</strong><span>This file may not contain a supported code symbol.</span></div>}
          </> : <div className="empty-file"><Icon name="files" size={22} /><strong>Select a file</strong><span>Choose an indexed file to inspect its code chunks.</span></div>}
        </div>
      </div>
    </>
  );
}

function Explorer({ chunks, loading, onRefresh }) {
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState(null);
  const filtered = useMemo(() => chunks.filter((chunk) => {
    const haystack = `${chunkFilePath(chunk)} ${chunk.metadata?.name || ""} ${chunk.content || ""}`.toLowerCase();
    return haystack.includes(query.toLowerCase());
  }), [chunks, query]);

  return (
    <>
      <PageTitle eyebrow="WORKBENCH / CHROMADB" title="Explore the index." description="Inspect the documents and metadata stored in your local vector collection." action={<button className="button button-secondary" onClick={onRefresh} disabled={loading}><Icon name="refresh" size={16} className={loading ? "spin" : ""} /> Refresh data</button>} />
      <div className="explorer-toolbar panel">
        <label className="search-field"><Icon name="search" size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search indexed documents, symbols, and paths…" /></label>
        <div className="collection-indicator"><span className="privacy-dot" />code_chunks <span>·</span> {chunks.length} documents</div>
      </div>
      <section className="panel collection-panel">
        <div className="table-heading"><span>DOCUMENT / SYMBOL</span><span>FILE PATH</span><span>LINES</span><span>TYPE</span><span /></div>
        {filtered.slice(0, 60).map((chunk, index) => (
          <button className={`collection-row ${selected?.id === chunk.id ? "active" : ""}`} key={chunk.id || index} onClick={() => setSelected(selected?.id === chunk.id ? null : chunk)}>
            <span className="collection-symbol"><span className="symbol-icon"><Icon name="code" size={14} /></span><strong>{chunk.metadata?.name || "Untitled chunk"}</strong></span>
            <span className="collection-path" title={chunkFilePath(chunk)}>{displayPath(chunkFilePath(chunk))}</span>
            <span className="collection-lines">{chunk.metadata?.start_line ?? "?"}–{chunk.metadata?.end_line ?? "?"}</span>
            <span className="type-chip">{(chunk.metadata?.type || "code").replace("Def", "").toLowerCase()}</span>
            <Icon name="chevron" size={14} className="collection-chevron" />
          </button>
        ))}
        {!filtered.length && <div className="list-placeholder">{loading ? "Loading indexed documents…" : "No indexed chunks match this search."}</div>}
        {filtered.length > 60 && <div className="table-footer">Showing 60 of {filtered.length} documents. Refine your search to see more.</div>}
      </section>
      {selected && <section className="panel document-detail"><PanelHeading title={selected.metadata?.name || "Indexed document"} description={`${chunkFilePath(selected)} · lines ${selected.metadata?.start_line ?? "?"}–${selected.metadata?.end_line ?? "?"}`} action={<button className="icon-button" aria-label="Close document detail" onClick={() => setSelected(null)}><Icon name="close" /></button>} /><pre><code>{selected.content}</code></pre></section>}
    </>
  );
}

function AskPage({ sessionId, setSessionId }) {
  const [question, setQuestion] = useState("");
  const [topK, setTopK] = useState(5);
  const [mode, setMode] = useState("answer");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [answer, setAnswer] = useState(null);
  const [results, setResults] = useState([]);
  const suggestions = ["Where is input validation handled?", "What functions are in the calculator?", "How does the app handle errors?"];

  async function submitQuestion(event) {
    event.preventDefault();
    const prompt = question.trim();
    if (!prompt || loading) return;
    setLoading(true);
    setError("");
    setAnswer(null);
    setResults([]);
    try {
      const retrievalPromise = apiRequest("/context", { method: "POST", body: JSON.stringify({ query: prompt, top_k: Number(topK) }) });
      if (mode === "retrieve") {
        const retrieved = await retrievalPromise;
        setResults(retrieved.results || []);
      } else {
        const response = await apiRequest("/ask", { method: "POST", body: JSON.stringify({ question: prompt, session_id: sessionId || null, top_k: Number(topK) }) });
        const retrieved = await retrievalPromise;
        setResults(retrieved.results || []);
        setAnswer(response);
        if (response.session_id) setSessionId(response.session_id);
      }
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageTitle eyebrow="WORKBENCH / ASK & RETRIEVE" title="Ask your codebase." description="Find relevant code and get grounded answers from your local model." />
      <div className="ask-layout">
        <section className="ask-main">
          <form className="panel question-panel" onSubmit={submitQuestion}>
            <label htmlFor="question-input" className="field-label">WHAT WOULD YOU LIKE TO KNOW?</label>
            <textarea id="question-input" value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Ask a question about your codebase…" rows={4} />
            <div className="question-controls">
              <label className="top-k-control">TOP-K <select value={topK} onChange={(event) => setTopK(event.target.value)}>{[3, 5, 8, 10, 15, 20].map((count) => <option key={count} value={count}>{count} chunks</option>)}</select></label>
              <div className="mode-toggle" aria-label="Query mode">
                <button type="button" className={mode === "answer" ? "active" : ""} onClick={() => setMode("answer")}><Icon name="sparkles" size={14} /> Answer</button>
                <button type="button" className={mode === "retrieve" ? "active" : ""} onClick={() => setMode("retrieve")}><Icon name="search" size={14} /> Retrieve only</button>
              </div>
              <button className="button button-primary submit-question" type="submit" disabled={!question.trim() || loading}>{loading ? "Searching…" : mode === "answer" ? "Ask locally" : "Retrieve context"}<Icon name="arrow" size={15} /></button>
            </div>
            {error && <div className="inline-error"><Icon name="alert" size={16} />{error}</div>}
          </form>

          {answer && <section className="panel answer-panel"><PanelHeading title="Grounded answer" description={`Local model · ${answer.retrieved_chunks ?? results.length} source chunks`} action={<span className="answer-badge"><Icon name="sparkles" size={13} /> GENERATED LOCALLY</span>} /><div className="answer-body">{answer.answer}</div></section>}
          <section className="sources-section">
            <div className="sources-heading"><div><h2>{mode === "retrieve" ? "Retrieved context" : "Source context"}</h2><p>{results.length ? `${results.length} ranked ${results.length === 1 ? "chunk" : "chunks"} · from your local index` : "Relevant code chunks will appear here."}</p></div>{results.length > 0 && <span className="subtle-count">{results.length} RESULTS</span>}</div>
            {results.map((chunk, index) => <article className="panel result-card" key={chunk.id || index}>
              <div className="result-heading"><span className="rank-number">{String(index + 1).padStart(2, "0")}</span><div className="result-location"><strong>{chunk.metadata?.name || "Code chunk"}</strong><span>{displayPath(chunk.metadata?.file_path || "Unknown file")} · L{chunk.metadata?.start_line ?? "?"}–{chunk.metadata?.end_line ?? "?"}</span></div>{typeof chunk.similarity === "number" && <span className="score-pill">{Math.round(chunk.similarity * 100)}% match</span>}</div>
              <pre><code>{chunk.content}</code></pre>
            </article>)}
            {!results.length && !answer && <div className="suggestion-box"><span className="suggestion-icon"><Icon name="sparkles" size={18} /></span><strong>Start with a question</strong><span>Try one of these to explore your codebase.</span><div className="suggestions">{suggestions.map((item) => <button key={item} onClick={() => setQuestion(item)}>{item}<Icon name="arrow" size={13} /></button>)}</div></div>}
          </section>
        </section>
        <aside className="ask-aside">
          <div className="panel how-panel"><span className="aside-icon"><Icon name="sparkles" size={18} /></span><h3>Grounded in your code</h3><p>Your question is matched against indexed chunks. Answers are generated by your locally configured model—never sent to a cloud API.</p><div className="how-step"><span>01</span><span>Retrieve matching code</span></div><div className="how-step"><span>02</span><span>Generate a grounded answer</span></div></div>
          <div className="privacy-note"><span className="privacy-dot" /><span><strong>Local by design</strong><br />Your code and questions stay on this machine.</span></div>
        </aside>
      </div>
    </>
  );
}

function PatchPage({ workspace }) {
  const [intent, setIntent] = useState("");
  const [maxAttempts, setMaxAttempts] = useState(3);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [runWorkspace, setRunWorkspace] = useState("");

  useEffect(() => {
    setResult(null);
    setError("");
    setRunWorkspace("");
  }, [workspace]);

  async function runPatchLoop(event) {
    event.preventDefault();
    if (!intent.trim() || !workspace || running) return;

    setRunning(true);
    setError("");
    setResult(null);
    setRunWorkspace(workspace);
    try {
      const response = await apiRequest("/patch-loop", {
        method: "POST",
        body: JSON.stringify({
          task: intent.trim(),
          workspace,
          max_attempts: Number(maxAttempts),
        }),
      });
      setResult(response);
    } catch (requestError) {
      setError(requestError.message.startsWith("404:")
        ? "The running API does not expose /patch-loop yet. Restart it to enable patch generation."
        : requestError.message);
    } finally {
      setRunning(false);
    }
  }

  const rolledBack = result?.attempts?.some((attempt) => attempt.rolled_back);
  const stages = [
    ["Generate structured JSON", result ? result.patch ? "DONE" : "FAILED" : running ? "RUNNING" : "READY"],
    ["Run sanity checks", result ? result.success ? "PASSED" : "ATTEMPTS FINISHED" : running ? "RUNNING" : "READY"],
    ["Apply atomically", result?.success ? "APPLIED" : rolledBack ? "ROLLED BACK" : result ? "NOT APPLIED" : running ? "RUNNING" : "READY"],
    ["Validate or roll back", result ? result.success ? "PASSED" : rolledBack ? "ROLLED BACK" : "FAILED" : running ? "RUNNING" : "READY"],
  ];

  return (
    <>
      <PageTitle eyebrow="WORKBENCH / PATCH LOOP" title="Make a change, safely." description="Generate a structured patch, validate it, and roll back automatically if checks fail." />
      <section className="patch-intro panel">
        <div className="patch-intro-icon"><Icon name="git" size={21} /></div><div><strong>Generate · Apply · Validate · Roll back</strong><p>Every patch is checked before it touches your files and validated against your project configuration.</p></div>
        <span className={`status-tag ${result ? result.success ? "success" : "failure" : workspace ? "ready" : "unavailable"}`}><span />{result ? result.success ? "VALIDATED" : "NOT VALIDATED" : workspace ? "READY" : "SELECT WORKSPACE"}</span>
      </section>
      <div className="patch-layout">
        <form className="panel patch-form" onSubmit={runPatchLoop}>
          <PanelHeading title="Describe your change" description="Be specific about the files or behavior you want to update." />
          <label className="field-label" htmlFor="patch-intent">CHANGE REQUEST</label>
          <textarea id="patch-intent" rows={6} value={intent} onChange={(event) => setIntent(event.target.value)} placeholder="For example: Add a healthcheck route that returns the service status…" />
          <div className="patch-form-footer">
            <label className="attempt-control">MAX ATTEMPTS <select value={maxAttempts} onChange={(event) => setMaxAttempts(event.target.value)}>{[1, 2, 3].map((count) => <option key={count} value={count}>{count}</option>)}</select></label>
            <button className="button button-primary" type="submit" disabled={!intent.trim() || !workspace || running}>
              {running ? "Generating · validating…" : "Run patch loop"} <Icon name={running ? "refresh" : "arrow"} size={15} className={running ? "spin" : ""} />
            </button>
          </div>
          {!workspace && <div className="notice notice-warning"><Icon name="alert" size={17} /><div><strong>Select a workspace first</strong><span>Choose a workspace from the sidebar before starting a patch loop.</span></div></div>}
          {error && <div className="inline-error"><Icon name="alert" size={16} />{error}</div>}
          {result && <div className={`patch-result-summary ${result.success ? "success" : "failure"}`}><Icon name={result.success ? "check" : "alert"} size={17} /><div><strong>{result.summary || result.message}</strong><span>{runWorkspace ? `Workspace: ${runWorkspace} · ` : ""}{result.success ? "Patch passed validation." : result.message}</span></div></div>}
        </form>
        <aside className="patch-side">
          <section className="panel patch-stages"><PanelHeading title="Patch lifecycle" description="A safe, bounded change process." />{stages.map(([stage, state], index) => <div className="stage-row" key={stage}><span className="stage-number">{String(index + 1).padStart(2, "0")}</span><span>{stage}</span><span className={`stage-state ${state.toLowerCase().replaceAll(" ", "-")}`}>{state}</span></div>)}</section>
          <section className="panel patch-output"><PanelHeading title="Patch output" description="Structured JSON · not a diff" />{result?.patch ? <pre><code>{JSON.stringify(result.patch, null, 2)}</code></pre> : <div className="patch-output-empty"><Icon name="code" size={19} /><span>{result ? "No valid patch was produced." : "Your patch JSON will appear here after the loop finishes."}</span></div>}</section>
        </aside>
      </div>
      {result?.attempts?.length > 0 && <section className="panel patch-attempts"><PanelHeading title="Validation attempts" description={`${result.attempts.length} ${result.attempts.length === 1 ? "attempt" : "attempts"} recorded · ${result.success ? "changes kept" : "failed changes rolled back"}`} />{result.attempts.map((attempt) => <article className="attempt-card" key={attempt.attempt}><div className="attempt-heading"><span className="stage-number">ATTEMPT {String(attempt.attempt).padStart(2, "0")}</span><span className={`attempt-status ${attempt.success ? "success" : "failure"}`}>{attempt.success ? "VALIDATED" : attempt.rolled_back ? "ROLLED BACK" : "FAILED"}</span></div><pre><code>{attempt.output || "No validation output."}</code></pre></article>)}</section>}
    </>
  );
}

function App() {
  const [page, setPage] = useState("overview");
  const [apiState, setApiState] = useState("checking");
  const [workspace, setWorkspace] = useState("");
  const [watching, setWatching] = useState(false);
  const [stats, setStats] = useState(null);
  const [files, setFiles] = useState([]);
  const [chunks, setChunks] = useState([]);
  const [activity, setActivity] = useState([]);
  const [eventError, setEventError] = useState(null);
  const [errors, setErrors] = useState({});
  const [refreshing, setRefreshing] = useState(false);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [selectingWorkspace, setSelectingWorkspace] = useState(false);
  const [sessionId, setSessionId] = useState(() => localStorage.getItem("ioc-session-id") || "");

  const setSession = useCallback((value) => {
    setSessionId(value);
    localStorage.setItem("ioc-session-id", value);
  }, []);

  const refresh = useCallback(async (polling = false) => {
    if (!polling) setRefreshing(true);
    const endpoints = [
      ["status", "/status"],
      ["workspace", "/workspace"],
      ["stats", "/stats"],
      ["files", "/files"],
      ["chunks", "/chunks"],
    ];
    const responses = await Promise.allSettled(endpoints.map(([, path]) => apiRequest(path)));
    const nextErrors = {};
    responses.forEach((result, index) => {
      const [key] = endpoints[index];
      if (result.status === "rejected") nextErrors[key] = result.reason.message;
    });
    const statusResult = responses[0];
    setApiState(statusResult.status === "fulfilled" ? "online" : "offline");
    if (responses[1].status === "fulfilled") {
      setWorkspace(responses[1].value.workspace || "");
      setWatching(Boolean(responses[1].value.watching));
    }
    if (responses[2].status === "fulfilled") setStats(responses[2].value);
    if (responses[3].status === "fulfilled") setFiles(responses[3].value.files || []);
    if (responses[4].status === "fulfilled") {
      setChunks(normalizeChunks(responses[4].value));
    }
    setErrors(nextErrors);
    setRefreshing(false);
  }, []);

  useEffect(() => {
    refresh();
    const timer = window.setInterval(() => refresh(true), 12000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  useEffect(() => {
    let active = true;
    let fallbackTimer = null;
    let stream;
    const mergeEvents = (incoming) => {
      setActivity((current) => {
        const byId = new Map(current.map((item) => [item.id, item]));
        incoming.forEach((item) => byId.set(item.id, item));
        return [...byId.values()].sort((a, b) => b.id - a.id).slice(0, 20);
      });
    };

    const refreshEventHistory = () => apiRequest("/events/history?limit=20")
      .then((response) => {
        if (active) {
          mergeEvents(response.events || []);
          if (!fallbackTimer) setEventError(null);
        }
      })
      .catch((error) => {
        if (!active) return;
        if (error.message.startsWith("404:")) {
          setEventError({
            title: "Restart the API to enable event history",
            message: "The running API is missing the event history route. Restart it to load persisted events and live updates.",
          });
          if (fallbackTimer) window.clearInterval(fallbackTimer);
          fallbackTimer = null;
          stream?.close();
          return;
        }
        setEventError({
          title: "Live activity is reconnecting",
          message: `Saved activity could not be refreshed: ${error.message}`,
        });
      });

    stream = new EventSource(`${API_BASE}/events`);
    const startFallback = () => {
      setEventError({
        title: "Live activity is reconnecting",
        message: "Saved events will keep refreshing while the live connection retries.",
      });
      if (!fallbackTimer) {
        refreshEventHistory();
        fallbackTimer = window.setInterval(refreshEventHistory, 5000);
      }
    };
    const handleEvent = (message) => {
      try {
        mergeEvents([JSON.parse(message.data)]);
      } catch {
        stream.close();
        setEventError({
          title: "Live event data could not be read",
          message: "The API sent an invalid message. Showing saved events while reconnecting.",
        });
        if (!fallbackTimer) {
          refreshEventHistory();
          fallbackTimer = window.setInterval(refreshEventHistory, 5000);
        }
      }
    };
    EVENT_NAMES.forEach((eventName) => stream.addEventListener(eventName, handleEvent));
    stream.onopen = () => {
      if (fallbackTimer) window.clearInterval(fallbackTimer);
      fallbackTimer = null;
      setEventError(null);
    };
    stream.onerror = startFallback;

    return () => {
      active = false;
      if (fallbackTimer) window.clearInterval(fallbackTimer);
      stream.close();
    };
  }, []);

  async function selectWorkspace(path) {
    setSelectingWorkspace(true);
    try {
      await apiRequest("/workspace/select", { method: "POST", body: JSON.stringify({ path }) });
      setPickerOpen(false);
      await refresh();
    } catch (error) {
      setErrors((current) => ({ ...current, workspace: error.message }));
    } finally {
      setSelectingWorkspace(false);
    }
  }

  const pageInfo = NAV_ITEMS.find((item) => item.id === page);
  const watchingEnabled = Boolean(watching);

  return (
    <div className="app-shell">
      <Sidebar page={page} setPage={setPage} workspace={workspace} watching={watchingEnabled} onChooseWorkspace={() => setPickerOpen(true)} apiState={apiState} />
      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>IoC</span><Icon name="chevron" size={13} /><strong>{pageInfo?.label || "Overview"}</strong></div>
          <div className="topbar-actions"><span className={`system-pill ${apiState}`}><span />{apiState === "online" ? "LOCAL SYSTEM ONLINE" : apiState === "checking" ? "CHECKING LOCAL API" : "LOCAL API OFFLINE"}</span><span className="topbar-divider" /><span className="local-avatar">I</span></div>
        </header>
        <div className="page-content">
          {page === "overview" && <Overview stats={stats} files={files} chunks={chunks} workspace={workspace} watching={watchingEnabled} activity={activity} errors={errors} eventError={eventError} onRefresh={() => refresh()} refreshing={refreshing} onChooseWorkspace={() => setPickerOpen(true)} />}
          {page === "files" && <FilesPage files={files} chunks={chunks} />}
          {page === "explorer" && <Explorer chunks={chunks} loading={refreshing} onRefresh={() => refresh()} />}
          {page === "ask" && <AskPage sessionId={sessionId} setSessionId={setSession} />}
          {page === "patch" && <PatchPage workspace={workspace} />}
          <footer className="page-footer"><span>Inception of Context</span><span>Everything stays on your machine <span className="privacy-dot" /></span></footer>
        </div>
      </main>
      <WorkspacePicker open={pickerOpen} onClose={() => setPickerOpen(false)} onSelect={selectWorkspace} busy={selectingWorkspace} />
    </div>
  );
}

export default App;
