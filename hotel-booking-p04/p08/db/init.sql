-- P07: Mehmonxona bron qilish jadvallari va boshlang'ich xonalar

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
    status TEXT NOT NULL CHECK (status IN ('Confirmed', 'Cancelled'))
);

INSERT INTO rooms (number, room_type, nightly_rate, in_service)
VALUES
    ('R7', 'Standard', 100, TRUE),
    ('R8', 'Deluxe', 150, TRUE)
ON CONFLICT (number) DO NOTHING;
