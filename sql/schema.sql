-- chunks metadata
CREATE TABLE IF NOT EXISTS chunks (
  id bigint PRIMARY KEY,
  source_name text NOT NULL,
  doc_id text NOT NULL,
  metadata jsonb,
  text text,
  updated_at timestamptz DEFAULT now()
);

-- ingestion progress per-source
CREATE TABLE IF NOT EXISTS ingest_progress (
  source_name text PRIMARY KEY,
  last_synced timestamptz
);

-- optional: store raw doc registry
CREATE TABLE IF NOT EXISTS docs (
  source_name text,
  doc_id text,
  title text,
  url text,
  updated_at timestamptz,
  PRIMARY KEY (source_name, doc_id)
);
