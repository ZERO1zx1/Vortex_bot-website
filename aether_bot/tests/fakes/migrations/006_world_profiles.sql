CREATE TABLE character_profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
    class_id TEXT NOT NULL,
    region_id TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_character_profiles_region ON character_profiles(region_id, user_id);

CREATE TABLE player_discoveries (
    discovery_order INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    discovery_id TEXT NOT NULL,
    discovery_type TEXT NOT NULL CHECK (discovery_type IN ('region', 'location', 'story')),
    discovered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, discovery_id)
);
CREATE INDEX idx_player_discoveries_recent
    ON player_discoveries(user_id, discovery_order);
