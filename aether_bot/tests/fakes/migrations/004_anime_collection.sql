CREATE TABLE character_collection (
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL,
    copies INTEGER NOT NULL DEFAULT 1 CHECK (copies > 0),
    first_collected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, character_id)
);
CREATE INDEX idx_character_collection_rank ON character_collection(character_id, copies DESC);
CREATE TABLE character_wishes (
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, character_id)
);
CREATE TABLE character_rolls (
    message_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL,
    cost INTEGER NOT NULL CHECK (cost >= 0),
    duplicate INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_character_rolls_user ON character_rolls(user_id, created_at DESC);
CREATE TABLE character_gifts (
    message_id INTEGER PRIMARY KEY,
    sender_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    recipient_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (sender_id <> recipient_id)
);
CREATE INDEX idx_character_gifts_recipient ON character_gifts(recipient_id, created_at DESC);
