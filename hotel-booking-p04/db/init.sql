-- P09–P12: btree_gist, sequence, exclusion constraint, idempotency_keys va replicator roli

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'replicator') THEN
        CREATE ROLE replicator WITH REPLICATION LOGIN PASSWORD 'repl_password';
    END IF;
END
$$;

CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE SEQUENCE IF NOT EXISTS reservation_id_seq START 101;

CREATE TABLE IF NOT EXISTS rooms (
    number TEXT PRIMARY KEY,
    room_type TEXT NOT NULL,
    nightly_rate INTEGER NOT NULL DEFAULT 100,
    in_service BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS reservations (
    id TEXT PRIMARY KEY,
    guest_name TEXT NOT NULL,
    guest_email TEXT NOT NULL,
    room_number TEXT NOT NULL REFERENCES rooms(number),
    check_in DATE NOT NULL,
    check_out DATE NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Pending', 'Confirmed', 'Cancelled')),
    special_request TEXT NOT NULL DEFAULT '',
    version_vector JSONB NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT no_overlapping_confirmed_bookings
        EXCLUDE USING gist (
            room_number WITH =,
            daterange(check_in, check_out, '[)') WITH &&
        )
        WHERE (status = 'Confirmed')
);

CREATE TABLE IF NOT EXISTS idempotency_keys (
    key TEXT PRIMARY KEY,
    request_hash TEXT NOT NULL,
    reservation_id TEXT REFERENCES reservations(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS decisions (
    tx_id TEXT PRIMARY KEY,
    decision TEXT NOT NULL CHECK (decision IN ('COMMIT', 'ABORT')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS outbox (
    id BIGSERIAL PRIMARY KEY,
    note_id TEXT UNIQUE NOT NULL,
    payload JSONB NOT NULL,
    sent_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS emails (
    note_id TEXT PRIMARY KEY,
    reservation_id TEXT NOT NULL,
    guest_email TEXT NOT NULL,
    sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS saga_runs (
    saga_id TEXT PRIMARY KEY,
    reservation_id TEXT NOT NULL,
    step TEXT NOT NULL,
    status TEXT NOT NULL,
    needs_manual_review BOOLEAN NOT NULL DEFAULT FALSE,
    error_detail TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS clashes (
    id BIGSERIAL PRIMARY KEY,
    reservation_id TEXT NOT NULL,
    incoming_request TEXT NOT NULL,
    incoming_vector JSONB NOT NULL,
    existing_request TEXT NOT NULL,
    existing_vector JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO rooms (number, room_type, nightly_rate, in_service)
VALUES
    ('R7', 'Standard', 100, TRUE),
    ('R8', 'Deluxe', 150, TRUE)
ON CONFLICT (number) DO NOTHING;
