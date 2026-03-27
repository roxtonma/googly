-- Add adapter support to googly_api_sources.
-- Run in Supabase SQL editor.

ALTER TABLE googly_api_sources ADD COLUMN IF NOT EXISTS adapter TEXT;
ALTER TABLE googly_api_sources ADD COLUMN IF NOT EXISTS adapter_config JSONB;
