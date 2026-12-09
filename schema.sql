CREATE TABLE IF NOT EXISTS members (
    member_number TEXT PRIMARY KEY NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    item_id INTEGER PRIMARY KEY,
    item_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS baskets (
    basket_id INTEGER PRIMARY KEY,
    member_number TEXT NOT NULL REFERENCES members(member_number),
    basket_date TEXT NOT NULL,
    UNIQUE (member_number, basket_date)
);

CREATE TABLE IF NOT EXISTS basket_items (
    basket_id INTEGER NOT NULL REFERENCES baskets(basket_id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (basket_id, item_id)
);

CREATE INDEX IF NOT EXISTS idx_baskets_date ON baskets(basket_date);
CREATE INDEX IF NOT EXISTS idx_basket_items_item ON basket_items(item_id);
