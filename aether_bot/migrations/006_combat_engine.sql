CREATE TABLE xp_awards (
    idempotency_key TEXT PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    source TEXT NOT NULL,
    requested_amount BIGINT NOT NULL CHECK (requested_amount >= 0),
    multiplier DOUBLE PRECISION NOT NULL CHECK (multiplier >= 0),
    applied_xp BIGINT NOT NULL CHECK (applied_xp >= 0),
    previous_level INTEGER NOT NULL,
    new_level INTEGER NOT NULL,
    xp_remaining BIGINT NOT NULL CHECK (xp_remaining >= 0),
    skill_points_awarded INTEGER NOT NULL CHECK (skill_points_awarded >= 0),
    coins_awarded BIGINT NOT NULL CHECK (coins_awarded >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_xp_awards_user_recent ON xp_awards(user_id, created_at DESC);

CREATE TABLE combat_sessions (
    session_id TEXT PRIMARY KEY,
    start_message_id BIGINT UNIQUE NOT NULL,
    mode TEXT NOT NULL CHECK (mode IN ('pve', 'pvp')),
    status TEXT NOT NULL CHECK (
        status IN ('invited', 'active', 'won', 'lost', 'draw', 'fled', 'expired')
    ),
    owner_user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    opponent_user_id BIGINT REFERENCES users(user_id) ON DELETE RESTRICT,
    region_id TEXT,
    enemy_id TEXT,
    turn_user_id BIGINT REFERENCES users(user_id) ON DELETE RESTRICT,
    turn_number INTEGER NOT NULL DEFAULT 0 CHECK (turn_number >= 0),
    state_json TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((mode = 'pve' AND opponent_user_id IS NULL AND enemy_id IS NOT NULL) OR
           (mode = 'pvp' AND opponent_user_id IS NOT NULL AND enemy_id IS NULL))
);
CREATE INDEX idx_combat_sessions_owner_status
    ON combat_sessions(owner_user_id, status, updated_at DESC);
CREATE INDEX idx_combat_sessions_expiry
    ON combat_sessions(status, expires_at) WHERE status IN ('invited', 'active');

CREATE TABLE active_combatants (
    user_id BIGINT PRIMARY KEY REFERENCES users(user_id) ON DELETE RESTRICT,
    session_id TEXT NOT NULL REFERENCES combat_sessions(session_id) ON DELETE CASCADE,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (session_id, user_id)
);
CREATE INDEX idx_active_combatants_session ON active_combatants(session_id);

CREATE TABLE combat_actions (
    action_message_id BIGINT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES combat_sessions(session_id) ON DELETE RESTRICT,
    actor_user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    action_type TEXT NOT NULL CHECK (action_type IN ('attack', 'defend', 'ability', 'flee', 'accept')),
    summary TEXT NOT NULL,
    state_json_after TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_combat_actions_session ON combat_actions(session_id, created_at);

CREATE TABLE combat_rewards (
    session_id TEXT NOT NULL REFERENCES combat_sessions(session_id) ON DELETE RESTRICT,
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    xp_awarded INTEGER NOT NULL CHECK (xp_awarded >= 0),
    coins_awarded BIGINT NOT NULL CHECK (coins_awarded >= 0),
    delivered_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (session_id, user_id)
);
CREATE INDEX idx_combat_rewards_pending ON combat_rewards(delivered_at) WHERE delivered_at IS NULL;

ALTER TABLE xp_awards ENABLE ROW LEVEL SECURITY;
ALTER TABLE combat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE active_combatants ENABLE ROW LEVEL SECURITY;
ALTER TABLE combat_actions ENABLE ROW LEVEL SECURITY;
ALTER TABLE combat_rewards ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON xp_awards, combat_sessions, active_combatants, combat_actions, combat_rewards
    FROM anon, authenticated;
GRANT SELECT, INSERT ON xp_awards TO aether_runtime;
GRANT SELECT, INSERT, UPDATE ON combat_sessions TO aether_runtime;
GRANT SELECT, INSERT, DELETE ON active_combatants TO aether_runtime;
GRANT SELECT, INSERT ON combat_actions TO aether_runtime;
GRANT SELECT, INSERT, UPDATE ON combat_rewards TO aether_runtime;
CREATE POLICY aether_bot_access ON xp_awards FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE POLICY aether_bot_access ON combat_sessions FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE POLICY aether_bot_access ON active_combatants FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE POLICY aether_bot_access ON combat_actions FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
CREATE POLICY aether_bot_access ON combat_rewards FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
