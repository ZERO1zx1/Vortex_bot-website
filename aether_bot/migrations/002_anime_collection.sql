CREATE TABLE character_collection (
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL,
    copies INTEGER NOT NULL DEFAULT 1 CHECK (copies > 0),
    first_collected_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, character_id)
);
CREATE INDEX idx_character_collection_rank ON character_collection(character_id, copies DESC);

CREATE TABLE character_wishes (
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, character_id)
);

CREATE TABLE character_rolls (
    message_id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL,
    cost BIGINT NOT NULL CHECK (cost >= 0),
    duplicate BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_character_rolls_user ON character_rolls(user_id, created_at DESC);

CREATE TABLE character_gifts (
    message_id BIGINT PRIMARY KEY,
    sender_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    recipient_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (sender_id <> recipient_id)
);
CREATE INDEX idx_character_gifts_recipient ON character_gifts(recipient_id, created_at DESC);

ALTER TABLE character_collection ENABLE ROW LEVEL SECURITY;
ALTER TABLE character_wishes ENABLE ROW LEVEL SECURITY;
ALTER TABLE character_rolls ENABLE ROW LEVEL SECURITY;
ALTER TABLE character_gifts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON character_collection, character_wishes, character_rolls, character_gifts FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON character_collection, character_wishes, character_rolls, character_gifts TO aether_runtime;
CREATE POLICY aether_bot_access ON character_collection FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE POLICY aether_bot_access ON character_wishes FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE POLICY aether_bot_access ON character_rolls FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE POLICY aether_bot_access ON character_gifts FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
