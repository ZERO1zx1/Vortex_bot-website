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
ALTER TABLE journal_awards ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON journal_awards FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON journal_awards TO aether_runtime;
CREATE POLICY aether_bot_access ON journal_awards FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
ALTER TABLE journal_settings ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON journal_settings FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON journal_settings TO aether_runtime;
CREATE POLICY aether_bot_access ON journal_settings FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
ALTER TABLE card_offers ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON card_offers FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON card_offers TO aether_runtime;
CREATE POLICY aether_bot_access ON card_offers FOR ALL TO aether_runtime USING (true) WITH CHECK (true);
