CREATE TABLE IF NOT EXISTS fx_rates (
    rate_date   DATE            NOT NULL,
    base        VARCHAR(3)      NOT NULL,
    quote       VARCHAR(3)      NOT NULL,
    rate        NUMERIC(18, 6)  NOT NULL CHECK (rate > 0),
    ingested_at TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    PRIMARY KEY (rate_date, base, quote)
);

CREATE TABLE IF NOT EXISTS pipeline_audit_log (
    log_id          BIGSERIAL       PRIMARY KEY,
    run_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    rows_processed  INT             NOT NULL,
    status          VARCHAR(20)     NOT NULL,
    message         TEXT
);