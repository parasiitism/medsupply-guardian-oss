ALTER TABLE inventory
ADD COLUMN IF NOT EXISTS low_stock_threshold INTEGER
    NOT NULL
    DEFAULT 50
    CHECK (low_stock_threshold >= 0);