-- Googly persistence layer
-- Run once in the Supabase SQL editor.

CREATE TABLE IF NOT EXISTS googly_catalog (
  id            TEXT PRIMARY KEY,
  source_type   TEXT NOT NULL CHECK (source_type IN ('vector','sql','api')),
  domain        TEXT NOT NULL,
  keywords      TEXT[] NOT NULL DEFAULT '{}',
  description   TEXT NOT NULL,
  access_scope  TEXT[] NOT NULL DEFAULT '{all}',
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS googly_vector_chunks (
  id          TEXT PRIMARY KEY REFERENCES googly_catalog(id) ON DELETE CASCADE,
  title       TEXT,
  content     TEXT NOT NULL,
  source_name TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS googly_sql_data (
  id          TEXT PRIMARY KEY REFERENCES googly_catalog(id) ON DELETE CASCADE,
  table_name  TEXT NOT NULL,
  schema_def  JSONB,
  rows        JSONB NOT NULL DEFAULT '[]',
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS googly_api_sources (
  id                    TEXT PRIMARY KEY REFERENCES googly_catalog(id) ON DELETE CASCADE,
  source_name           TEXT NOT NULL,
  url                   TEXT,
  auth_header_name      TEXT,
  auth_header_value     TEXT,
  poll_interval_minutes INTEGER NOT NULL DEFAULT 60,
  next_poll_at          TIMESTAMPTZ,
  last_polled_at        TIMESTAMPTZ,
  cached_data           JSONB,
  retrieved_at          TIMESTAMPTZ,
  is_active             BOOLEAN NOT NULL DEFAULT TRUE,
  last_error            TEXT,
  created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION googly_set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$;

DROP TRIGGER IF EXISTS trg_googly_catalog_updated ON googly_catalog;
CREATE TRIGGER trg_googly_catalog_updated
  BEFORE UPDATE ON googly_catalog FOR EACH ROW EXECUTE FUNCTION googly_set_updated_at();

DROP TRIGGER IF EXISTS trg_googly_vector_updated ON googly_vector_chunks;
CREATE TRIGGER trg_googly_vector_updated
  BEFORE UPDATE ON googly_vector_chunks FOR EACH ROW EXECUTE FUNCTION googly_set_updated_at();

DROP TRIGGER IF EXISTS trg_googly_sql_updated ON googly_sql_data;
CREATE TRIGGER trg_googly_sql_updated
  BEFORE UPDATE ON googly_sql_data FOR EACH ROW EXECUTE FUNCTION googly_set_updated_at();

DROP TRIGGER IF EXISTS trg_googly_api_updated ON googly_api_sources;
CREATE TRIGGER trg_googly_api_updated
  BEFORE UPDATE ON googly_api_sources FOR EACH ROW EXECUTE FUNCTION googly_set_updated_at();
