CREATE TABLE notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    body        TEXT NOT NULL DEFAULT '',
    tags        TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL
);

CREATE TABLE contacts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL DEFAULT '',
    company     TEXT NOT NULL DEFAULT '',
    notes       TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL
);

CREATE TABLE drafts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    to_addr      TEXT NOT NULL,
    subject      TEXT NOT NULL,
    body         TEXT NOT NULL,
    in_reply_to  TEXT,
    status       TEXT NOT NULL DEFAULT 'draft',   -- draft | sent
    created_at   TEXT NOT NULL
);

CREATE TABLE reminders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    message     TEXT NOT NULL,
    due_at      TEXT NOT NULL,                    -- UTC ISO-8601
    channel     TEXT NOT NULL DEFAULT 'console',
    status      TEXT NOT NULL DEFAULT 'pending',  -- pending | fired | cancelled
    created_at  TEXT NOT NULL,
    fired_at    TEXT
);
CREATE INDEX idx_reminders_due ON reminders (status, due_at);

CREATE TABLE approvals (
    id          TEXT PRIMARY KEY,
    action      TEXT NOT NULL,
    payload     TEXT NOT NULL,                    -- JSON
    summary     TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'pending',  -- pending | running | approved | rejected | failed
    created_at  TEXT NOT NULL,
    decided_at  TEXT,
    result      TEXT                              -- JSON
);

CREATE TABLE outbox (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    channel     TEXT NOT NULL,
    message     TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
