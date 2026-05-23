-- EventMaster schema
-- single event table with a category column
-- conference is the only category built so far

DROP TABLE IF EXISTS audit_log;
DROP TABLE IF EXISTS email_outbox;
DROP TABLE IF EXISTS registration;
DROP TABLE IF EXISTS attendee;
DROP TABLE IF EXISTS session;
DROP TABLE IF EXISTS speaker;
DROP TABLE IF EXISTS ticket_type;
DROP TABLE IF EXISTS event;
DROP TABLE IF EXISTS user;

CREATE TABLE user (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  name          TEXT NOT NULL,
  email         TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('organiser', 'coordinator', 'administrator')),
  active        INTEGER NOT NULL DEFAULT 1,
  last_login    TIMESTAMP
);

CREATE TABLE event (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  name          TEXT NOT NULL,
  category      TEXT NOT NULL DEFAULT 'conference',
  status        TEXT NOT NULL DEFAULT 'draft',
  venue_address TEXT,
  room_config   TEXT,
  start_dt      TIMESTAMP,
  end_dt        TIMESTAMP,
  capacity      INTEGER NOT NULL DEFAULT 0,
  colour_theme  TEXT DEFAULT '#004225',
  logo_url      TEXT,
  created_by    INTEGER,
  FOREIGN KEY (created_by) REFERENCES user (id)
);

-- ticket tiers. pricing_strategy maps to the class used at booking time
CREATE TABLE ticket_type (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id      INTEGER NOT NULL,
  name          TEXT NOT NULL,
  pricing_strategy TEXT NOT NULL DEFAULT 'standard',
  price         REAL NOT NULL DEFAULT 0,
  quantity_cap  INTEGER NOT NULL DEFAULT 0,
  quantity_sold INTEGER NOT NULL DEFAULT 0,
  sales_start   TIMESTAMP,
  sales_end     TIMESTAMP,
  FOREIGN KEY (event_id) REFERENCES event (id)
);

CREATE TABLE speaker (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id      INTEGER NOT NULL,
  name          TEXT NOT NULL,
  bio           TEXT,
  contact_email TEXT,
  materials_url TEXT,
  FOREIGN KEY (event_id) REFERENCES event (id)
);

CREATE TABLE session (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id      INTEGER NOT NULL,
  title         TEXT NOT NULL,
  track         TEXT,
  room          TEXT,
  speaker_id    INTEGER,
  start_dt      TIMESTAMP,
  duration_min  INTEGER DEFAULT 60,
  FOREIGN KEY (event_id) REFERENCES event (id),
  FOREIGN KEY (speaker_id) REFERENCES speaker (id)
);

CREATE TABLE attendee (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  name            TEXT NOT NULL,
  email           TEXT NOT NULL,
  dietary         TEXT,
  special_requests TEXT
);

CREATE TABLE registration (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id       INTEGER NOT NULL,
  attendee_id    INTEGER NOT NULL,
  ticket_type_id INTEGER NOT NULL,
  booking_ref    TEXT UNIQUE NOT NULL,
  payment_status TEXT NOT NULL DEFAULT 'pending',
  amount         REAL NOT NULL DEFAULT 0,
  checked_in     INTEGER NOT NULL DEFAULT 0,
  created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (event_id) REFERENCES event (id),
  FOREIGN KEY (attendee_id) REFERENCES attendee (id),
  FOREIGN KEY (ticket_type_id) REFERENCES ticket_type (id)
);

-- outbox table so the email observer has somewhere to write confirmations
CREATE TABLE email_outbox (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  to_email   TEXT NOT NULL,
  subject    TEXT NOT NULL,
  body       TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE audit_log (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER,
  action     TEXT NOT NULL,
  detail     TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
