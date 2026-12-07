-- P12b: To'lovlar bazasi (accounts va payments jadvallari)

CREATE TABLE IF NOT EXISTS accounts (
    guest_name TEXT PRIMARY KEY,
    balance INTEGER NOT NULL CHECK (balance >= 0)
);

CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY,
    reservation_id TEXT NOT NULL,
    guest_name TEXT NOT NULL REFERENCES accounts(guest_name),
    amount INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Paid', 'Refunded')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO accounts (guest_name, balance)
VALUES
    ('Madina', 1000),
    ('Otabek', 1000),
    ('Nilufar', 1000)
ON CONFLICT (guest_name) DO NOTHING;
