CREATE TABLE journal_awards (
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    award_id TEXT NOT NULL,
    PRIMARY KEY (user_id, award_id)
);
CREATE TABLE journal_settings (
    user_id BIGINT PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
    title_id TEXT,
    featured_card TEXT
);
CREATE TABLE card_offers (
    offer_id BIGINT PRIMARY KEY,
    sender_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    recipient_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    offered TEXT NOT NULL,
    requested TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','accepted','cancelled')),
    CHECK(sender_id <> recipient_id),
    CHECK(offered <> requested)
);
