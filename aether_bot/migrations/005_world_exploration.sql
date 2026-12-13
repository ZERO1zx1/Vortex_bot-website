CREATE TABLE player_materials (
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    material_id TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, material_id)
);
CREATE INDEX idx_player_materials_quantity
    ON player_materials(material_id, quantity DESC);

CREATE TABLE world_encounters (
    message_id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    region_id TEXT NOT NULL,
    encounter_type TEXT NOT NULL CHECK (
        encounter_type IN ('resource', 'enemy', 'npc', 'location')
    ),
    encounter_id TEXT NOT NULL,
    xp_awarded INTEGER NOT NULL CHECK (xp_awarded >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_world_encounters_user_recent
    ON world_encounters(user_id, created_at DESC);

ALTER TABLE player_materials ENABLE ROW LEVEL SECURITY;
ALTER TABLE world_encounters ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON player_materials, world_encounters FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON player_materials, world_encounters TO aether_runtime;
CREATE POLICY aether_bot_access ON player_materials FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE POLICY aether_bot_access ON world_encounters FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
