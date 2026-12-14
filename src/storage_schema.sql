PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    config_name TEXT NOT NULL,
    config_hash TEXT NOT NULL,
    dataset_name TEXT,
    dataset_hash TEXT,
    seed INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS verdicts (
    verdict_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    sample_id TEXT,
    prompt TEXT NOT NULL,
    candidate_output TEXT NOT NULL,
    overall_score REAL NOT NULL,
    raw_confidence REAL NOT NULL,
    calibrated_confidence REAL NOT NULL,
    is_hallucinated_or_flawed INTEGER NOT NULL,
    routing_path TEXT NOT NULL,
    executive_summary TEXT NOT NULL,
    total_tokens_in INTEGER DEFAULT 0,
    total_tokens_out INTEGER DEFAULT 0,
    total_latency_ms REAL DEFAULT 0.0,
    cost_usd REAL DEFAULT 0.0,
    metadata_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES runs(run_id)
);

CREATE TABLE IF NOT EXISTS critic_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    verdict_id TEXT NOT NULL,
    critic_id TEXT NOT NULL,
    model_name TEXT NOT NULL,
    accuracy_score INTEGER NOT NULL,
    logic_score INTEGER NOT NULL,
    completeness_score INTEGER NOT NULL,
    self_confidence REAL NOT NULL,
    latency_ms REAL NOT NULL,
    raw_json TEXT NOT NULL,
    FOREIGN KEY (verdict_id) REFERENCES verdicts(verdict_id)
);

CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    verdict_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('confirmed', 'dismissed')),
    dimension TEXT NOT NULL,
    failure_type TEXT,
    quote TEXT NOT NULL,
    description TEXT NOT NULL,
    severity INTEGER NOT NULL,
    resolution_reasoning TEXT,
    FOREIGN KEY (verdict_id) REFERENCES verdicts(verdict_id)
);

CREATE TABLE IF NOT EXISTS disagreements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    verdict_id TEXT NOT NULL,
    disagreement_type TEXT NOT NULL,
    dimension TEXT NOT NULL,
    involved_critics_json TEXT NOT NULL,
    detail TEXT NOT NULL,
    resolution TEXT,
    FOREIGN KEY (verdict_id) REFERENCES verdicts(verdict_id)
);

CREATE INDEX IF NOT EXISTS idx_verdicts_run_id ON verdicts(run_id);
CREATE INDEX IF NOT EXISTS idx_issues_verdict_id ON issues(verdict_id);
CREATE INDEX IF NOT EXISTS idx_critic_reports_verdict_id ON critic_reports(verdict_id);
