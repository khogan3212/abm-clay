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
  final_sent_text TEXT,
  CONSTRAINT drafts_outcome_check CHECK (
    outcome IS NULL
    OR outcome IN ('approved', 'edited', 'ignored', 'escalated')
  )
);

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
