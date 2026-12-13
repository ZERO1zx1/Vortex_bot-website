CREATE TABLE profession_progress (
 user_id BIGINT NOT NULL REFERENCES users(user_id), profession TEXT NOT NULL,
 xp INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0), PRIMARY KEY(user_id, profession)
);
CREATE TABLE profession_selection (
 user_id BIGINT PRIMARY KEY REFERENCES users(user_id), profession TEXT NOT NULL
);
CREATE TABLE crafted_gear (
 gear_id BIGINT PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(user_id),
 recipe TEXT NOT NULL, enhancement INTEGER NOT NULL DEFAULT 0 CHECK (enhancement BETWEEN 0 AND 5)
);
CREATE TABLE resource_listings (
 listing_id BIGINT PRIMARY KEY, seller BIGINT NOT NULL REFERENCES users(user_id),
 material TEXT NOT NULL, quantity INTEGER NOT NULL CHECK (quantity > 0),
 price INTEGER NOT NULL CHECK (price > 0), state TEXT NOT NULL DEFAULT 'open'
 CHECK (state IN ('open','sold','cancelled')), buyer BIGINT REFERENCES users(user_id),
 settled_day TEXT
);
CREATE INDEX resource_listings_status ON resource_listings(state,listing_id);
CREATE TABLE workshop_actions (
 message_id BIGINT PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(user_id),
 detail TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
ALTER TABLE profession_progress ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON profession_progress FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON profession_progress TO aether_runtime;
CREATE POLICY aether_bot_access ON profession_progress FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
ALTER TABLE profession_selection ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON profession_selection FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON profession_selection TO aether_runtime;
CREATE POLICY aether_bot_access ON profession_selection FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
ALTER TABLE crafted_gear ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON crafted_gear FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON crafted_gear TO aether_runtime;
CREATE POLICY aether_bot_access ON crafted_gear FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
ALTER TABLE resource_listings ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON resource_listings FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON resource_listings TO aether_runtime;
CREATE POLICY aether_bot_access ON resource_listings FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
ALTER TABLE workshop_actions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON workshop_actions FROM anon, authenticated;
GRANT SELECT, INSERT ON workshop_actions TO aether_runtime;
CREATE POLICY aether_bot_access ON workshop_actions FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE TABLE workshop_movements (message_id BIGINT PRIMARY KEY REFERENCES workshop_actions(message_id), user_id BIGINT NOT NULL REFERENCES users(user_id), detail TEXT NOT NULL);
ALTER TABLE workshop_movements ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON workshop_movements FROM anon, authenticated;
GRANT SELECT, INSERT ON workshop_movements TO aether_runtime;
CREATE POLICY aether_bot_access ON workshop_movements FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
