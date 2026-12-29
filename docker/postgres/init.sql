CREATE TABLE inventory (
    id BIGSERIAL PRIMARY KEY,
    item_code TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    low_stock_threshold INTEGER NOT NULL DEFAULT 50 CHECK (low_stock_threshold >= 0),
    updated_at TIMESTAMPTZ NOT NULL
);

INSERT INTO inventory (item_code, quantity, updated_at) VALUES
    ('SYN-GLOVE-001', 240, '2026-01-01T08:00:00Z'),
    ('SYN-MASK-002', 500, '2026-01-01T08:05:00Z'),
    ('SYN-SYRINGE-003', 90, '2026-01-01T08:10:00Z');
