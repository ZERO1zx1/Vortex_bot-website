CREATE TABLE xp_awards (
    idempotency_key TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    source TEXT NOT NULL,
    requested_amount INTEGER NOT NULL CHECK (requested_amount >= 0),
    multiplier REAL NOT NULL CHECK (multiplier >= 0),
    applied_xp INTEGER NOT NULL CHECK (applied_xp >= 0),
    previous_level INTEGER NOT NULL,
    new_level INTEGER NOT NULL,
    xp_remaining INTEGER NOT NULL CHECK (xp_remaining >= 0),
    skill_points_awarded INTEGER NOT NULL CHECK (skill_points_awarded >= 0),
    coins_awarded INTEGER NOT NULL CHECK (coins_awarded >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_xp_awards_user_recent ON xp_awards(user_id, created_at DESC);

CREATE TABLE combat_sessions (
    session_id TEXT PRIMARY KEY,
    start_message_id INTEGER UNIQUE NOT NULL,
    mode TEXT NOT NULL CHECK (mode IN ('pve', 'pvp')),
    status TEXT NOT NULL CHECK (
        status IN ('invited', 'active', 'won', 'lost', 'draw', 'fled', 'expired')
    ),
    owner_user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    opponent_user_id INTEGER REFERENCES users(user_id) ON DELETE RESTRICT,
    region_id TEXT,
    enemy_id TEXT,
    turn_user_id INTEGER REFERENCES users(user_id) ON DELETE RESTRICT,
    turn_number INTEGER NOT NULL DEFAULT 0 CHECK (turn_number >= 0),
    state_json TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK ((mode = 'pve' AND opponent_user_id IS NULL AND enemy_id IS NOT NULL) OR
           (mode = 'pvp' AND opponent_user_id IS NOT NULL AND enemy_id IS NULL))
);
CREATE INDEX idx_combat_sessions_owner_status
    ON combat_sessions(owner_user_id, status, updated_at DESC);
CREATE INDEX idx_combat_sessions_expiry
    ON combat_sessions(status, expires_at);

CREATE TABLE active_combatants (
    user_id INTEGER PRIMARY KEY REFERENCES users(user_id) ON DELETE RESTRICT,
    session_id TEXT NOT NULL REFERENCES combat_sessions(session_id) ON DELETE CASCADE,
    joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (session_id, user_id)
);
CREATE INDEX idx_active_combatants_session ON active_combatants(session_id);

CREATE TABLE combat_actions (
    action_message_id INTEGER PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES combat_sessions(session_id) ON DELETE RESTRICT,
    actor_user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    action_type TEXT NOT NULL CHECK (action_type IN ('attack', 'defend', 'ability', 'flee', 'accept')),
    summary TEXT NOT NULL,
    state_json_after TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_combat_actions_session ON combat_actions(session_id, created_at);

CREATE TABLE combat_rewards (
    session_id TEXT NOT NULL REFERENCES combat_sessions(session_id) ON DELETE RESTRICT,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    xp_awarded INTEGER NOT NULL CHECK (xp_awarded >= 0),
    coins_awarded INTEGER NOT NULL CHECK (coins_awarded >= 0),
    delivered_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (session_id, user_id)
);
CREATE INDEX idx_combat_rewards_pending ON combat_rewards(delivered_at);
