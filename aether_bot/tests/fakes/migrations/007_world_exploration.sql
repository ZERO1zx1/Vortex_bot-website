CREATE TABLE player_materials (
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    material_id TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, material_id)
);
CREATE INDEX idx_player_materials_quantity
    ON player_materials(material_id, quantity DESC);

CREATE TABLE world_encounters (
    message_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    region_id TEXT NOT NULL,
    encounter_type TEXT NOT NULL CHECK (
        encounter_type IN ('resource', 'enemy', 'npc', 'location')
    ),
    encounter_id TEXT NOT NULL,
    xp_awarded INTEGER NOT NULL CHECK (xp_awarded >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_world_encounters_user_recent
    ON world_encounters(user_id, created_at DESC);
