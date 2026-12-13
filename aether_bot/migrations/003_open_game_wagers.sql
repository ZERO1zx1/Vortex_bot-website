CREATE TABLE open_game_wagers (
    game_type TEXT NOT NULL CHECK (
        game_type IN ('duel', 'blackjack', 'minefield', 'crash')
    ),
    game_id TEXT NOT NULL,
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    amount BIGINT NOT NULL CHECK (amount > 0),
    status TEXT NOT NULL DEFAULT 'open' CHECK (
        status IN ('open', 'settled', 'refunded')
    ),
    opened_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    closed_at TIMESTAMPTZ,
    PRIMARY KEY (game_type, game_id, user_id),
    CHECK ((status = 'open' AND closed_at IS NULL) OR
           (status <> 'open' AND closed_at IS NOT NULL))
);

CREATE INDEX idx_open_game_wagers_status
    ON open_game_wagers(status, game_type, game_id)
    WHERE status = 'open';

ALTER TABLE open_game_wagers ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON open_game_wagers FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON open_game_wagers TO aether_runtime;
CREATE POLICY aether_bot_access ON open_game_wagers
    FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
