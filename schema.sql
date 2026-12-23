CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS drafts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  prospect JSONB NOT NULL,
  signal JSONB NOT NULL,
  company JSONB NOT NULL,
  generated JSONB NOT NULL,
  assigned_sdr TEXT,
  slack_ts TEXT,
  slack_channel TEXT,
  outcome TEXT,
  ignore_reason TEXT,
  gong_prospect_id TEXT,
  final_sent_text TEXT
);

-- Added after the first version. IF NOT EXISTS lets this file update an older database too.
ALTER TABLE drafts ADD COLUMN IF NOT EXISTS idempotency_key TEXT;
ALTER TABLE drafts ADD COLUMN IF NOT EXISTS claimed_at TIMESTAMPTZ;
ALTER TABLE drafts ADD COLUMN IF NOT EXISTS last_error TEXT;
ALTER TABLE drafts ADD COLUMN IF NOT EXISTS gong_flow_instance_id TEXT;
-- Goes up with every edit, so nobody approves or overwrites text they have not read.
ALTER TABLE drafts ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 1;

-- NULL        waiting for a person
-- approving   claimed by one approve request, which is talking to Gong
-- check_gong  Gong may or may not have enrolled the prospect; a person must look
-- approved, ignored   finished
-- edited, escalated   only in rows from the first version
ALTER TABLE drafts DROP CONSTRAINT IF EXISTS drafts_outcome_check;
ALTER TABLE drafts ADD CONSTRAINT drafts_outcome_check CHECK (
  outcome IS NULL
  OR outcome IN ('approving', 'check_gong', 'approved', 'ignored', 'edited', 'escalated')
);

-- One draft per signal, even when Clay sends it twice.
CREATE UNIQUE INDEX IF NOT EXISTS idx_drafts_idempotency_key ON drafts(idempotency_key);

CREATE INDEX IF NOT EXISTS idx_drafts_slack_ts ON drafts(slack_ts);

CREATE TABLE IF NOT EXISTS feedback (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  draft_id UUID NOT NULL REFERENCES drafts(id) ON DELETE CASCADE,
  signal_type TEXT NOT NULL,
  outcome TEXT NOT NULL,
  ignore_reason TEXT,
  original_text TEXT,
  final_sent_text TEXT,
  notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_feedback_signal_type ON feedback(signal_type);
