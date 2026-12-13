CREATE TABLE open_game_wagers (
    game_type TEXT NOT NULL CHECK (
        game_type IN ('duel', 'blackjack', 'minefield', 'crash')
    ),
    game_id TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    amount INTEGER NOT NULL CHECK (amount > 0),
    status TEXT NOT NULL DEFAULT 'open' CHECK (
        status IN ('open', 'settled', 'refunded')
    ),
    opened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TEXT,
    PRIMARY KEY (game_type, game_id, user_id),
    CHECK ((status = 'open' AND closed_at IS NULL) OR
           (status <> 'open' AND closed_at IS NOT NULL))
);
CREATE INDEX idx_open_game_wagers_status
    ON open_game_wagers(status, game_type, game_id)
    WHERE status = 'open';
