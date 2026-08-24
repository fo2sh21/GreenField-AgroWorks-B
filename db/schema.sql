CREATE TABLE Farms (
    farm_id INTEGER PRIMARY KEY,
    farm_name TEXT NOT NULL,
    location TEXT NOT NULL
);

CREATE TABLE Crops (
    crop_id INTEGER PRIMARY KEY,
    crop_name TEXT NOT NULL,
    growth_stage TEXT NOT NULL
);

CREATE TABLE Fields (
    field_id INTEGER PRIMARY KEY,
    farm_id INTEGER NOT NULL,
    crop_id INTEGER NOT NULL,
    field_name TEXT NOT NULL,
    site_name TEXT NOT NULL,
    size_acres REAL NOT NULL CHECK(size_acres > 0),
    last_treatment_date TEXT,
    last_treatment_chemical_id INTEGER,
    FOREIGN KEY (farm_id) REFERENCES Farms(farm_id),
    FOREIGN KEY (crop_id) REFERENCES Crops(crop_id),
    FOREIGN KEY (last_treatment_chemical_id) REFERENCES Chemicals(chemical_id)
);

CREATE TABLE Chemicals (
    chemical_id INTEGER PRIMARY KEY,
    chemical_name TEXT NOT NULL,
    chemical_type TEXT NOT NULL,
    is_restricted BOOLEAN NOT NULL,
    reentry_hours INTEGER NOT NULL CHECK(reentry_hours >= 0),
    stock_quantity INTEGER NOT NULL CHECK(stock_quantity >= 0)
);

CREATE TABLE Workers (
    worker_id INTEGER PRIMARY KEY,
    worker_name TEXT NOT NULL,
    role TEXT NOT NULL,
    is_certified BOOLEAN NOT NULL
);

CREATE TABLE Chemical_Applications (
    application_id INTEGER PRIMARY KEY,
    field_id INTEGER NOT NULL,
    chemical_id INTEGER NOT NULL,
    requested_by INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('Pending','Approved','Rejected','Completed')
    ),
    request_date DATE NOT NULL,
    FOREIGN KEY (field_id) REFERENCES Fields(field_id),
    FOREIGN KEY (chemical_id) REFERENCES Chemicals(chemical_id),
    FOREIGN KEY (requested_by) REFERENCES Workers(worker_id)
);

CREATE TABLE Approvals (
    approval_id INTEGER PRIMARY KEY,
    application_id INTEGER UNIQUE,
    approved_by INTEGER NOT NULL,
    decision TEXT NOT NULL CHECK (
        decision IN ('Approved','Rejected')
    ),
    approval_date DATE,
    FOREIGN KEY (application_id) REFERENCES Chemical_Applications(application_id),
    FOREIGN KEY (approved_by) REFERENCES Workers(worker_id)
);

CREATE TABLE Safety_Policies (
    policy_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE Inventory (
    inventory_id INTEGER PRIMARY KEY,
    chemical_id INTEGER NOT NULL UNIQUE,
    quantity_on_hand INTEGER NOT NULL CHECK(quantity_on_hand >= 0),
    unit TEXT NOT NULL,
    FOREIGN KEY (chemical_id) REFERENCES Chemicals(chemical_id)
);

CREATE TABLE EpisodicMemory (
    id INTEGER PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    source TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_em_session ON EpisodicMemory(session_id);
CREATE INDEX IF NOT EXISTS idx_em_created ON EpisodicMemory(created_at);
CREATE INDEX IF NOT EXISTS idx_em_source ON EpisodicMemory(source);

CREATE TABLE ConsolidatedFacts (
    id INTEGER PRIMARY KEY,
    fact_key TEXT NOT NULL UNIQUE,
    fact_value TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,
    last_updated TEXT NOT NULL,
    source TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cf_key ON ConsolidatedFacts(fact_key);
CREATE INDEX IF NOT EXISTS idx_cf_active ON ConsolidatedFacts(active);

CREATE TABLE FactHistory (
    id INTEGER PRIMARY KEY,
    fact_key TEXT NOT NULL,
    status TEXT NOT NULL,
    value TEXT,
    previous_value TEXT,
    source TEXT,
    resolution TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (fact_key) REFERENCES ConsolidatedFacts(fact_key)
);

CREATE INDEX IF NOT EXISTS idx_fh_key ON FactHistory(fact_key);

-- Platform tables: Tickets, HITL Tasks, Conversations

CREATE TABLE IF NOT EXISTS Tickets (
    ticket_id INTEGER PRIMARY KEY,
    graph_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    priority TEXT NOT NULL DEFAULT 'normal',
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    assigned_to TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_tickets_status ON Tickets(status);
CREATE INDEX IF NOT EXISTS idx_tickets_graph ON Tickets(graph_id);

CREATE TABLE IF NOT EXISTS HITLTasks (
    task_id INTEGER PRIMARY KEY,
    graph_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    checkpoint_id TEXT,
    node_name TEXT NOT NULL,
    task_type TEXT NOT NULL,
    payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    decision TEXT,
    decision_note TEXT,
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_hittl_status ON HITLTasks(status);
CREATE INDEX IF NOT EXISTS idx_hittl_run ON HITLTasks(run_id);

CREATE TABLE IF NOT EXISTS Conversations (
    message_id INTEGER PRIMARY KEY,
    run_id TEXT NOT NULL,
    graph_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_conv_run ON Conversations(run_id);

CREATE TABLE IF NOT EXISTS ToolRegistry (
    tool_name TEXT PRIMARY KEY,
    enabled INTEGER NOT NULL DEFAULT 1,
    roles TEXT NOT NULL DEFAULT '["field_hand","certified_applicator"]',
    description TEXT,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS RAGDocuments (
    doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL UNIQUE,
    filename TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);