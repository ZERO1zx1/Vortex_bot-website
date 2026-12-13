CREATE TABLE profession_progress (
 user_id INTEGER NOT NULL REFERENCES users(user_id), profession TEXT NOT NULL,
 xp INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0), PRIMARY KEY(user_id, profession)
);
CREATE TABLE profession_selection (
 user_id INTEGER PRIMARY KEY REFERENCES users(user_id), profession TEXT NOT NULL
);
CREATE TABLE crafted_gear (
 gear_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(user_id),
 recipe TEXT NOT NULL, enhancement INTEGER NOT NULL DEFAULT 0 CHECK (enhancement BETWEEN 0 AND 5)
);
CREATE TABLE resource_listings (
 listing_id INTEGER PRIMARY KEY, seller INTEGER NOT NULL REFERENCES users(user_id),
 material TEXT NOT NULL, quantity INTEGER NOT NULL CHECK (quantity > 0),
 price INTEGER NOT NULL CHECK (price > 0), state TEXT NOT NULL DEFAULT 'open'
 CHECK (state IN ('open','sold','cancelled')), buyer INTEGER REFERENCES users(user_id),
 settled_day TEXT
);
CREATE INDEX resource_listings_status ON resource_listings(state,listing_id);
CREATE TABLE workshop_actions (
 message_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(user_id),
 detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE workshop_movements (message_id BIGINT PRIMARY KEY REFERENCES workshop_actions(message_id), user_id BIGINT NOT NULL REFERENCES users(user_id), detail TEXT NOT NULL);
