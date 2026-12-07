-- P09: btree_gist, id ketma-ketligi va double-booking ni taqiqlovchi exclusion constraint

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
    status TEXT NOT NULL CHECK (status IN ('Confirmed', 'Cancelled')),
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

INSERT INTO rooms (number, room_type, nightly_rate, in_service)
VALUES
    ('R7', 'Standard', 100, TRUE),
    ('R8', 'Deluxe', 150, TRUE)
ON CONFLICT (number) DO NOTHING;
