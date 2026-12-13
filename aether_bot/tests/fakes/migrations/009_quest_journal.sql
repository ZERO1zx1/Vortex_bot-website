CREATE TABLE quest_journal (
    user_id BIGINT NOT NULL REFERENCES users(user_id),
    quest_id TEXT NOT NULL,
    period TEXT NOT NULL,
    stage INTEGER NOT NULL DEFAULT 0 CHECK (stage >= 0),
    progress INTEGER NOT NULL DEFAULT 0 CHECK (progress >= 0),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','ready','claimed')),
    reward_xp INTEGER NOT NULL CHECK (reward_xp > 0),
    delivered INTEGER NOT NULL DEFAULT 0 CHECK (delivered IN (0,1)),
    PRIMARY KEY (user_id, quest_id, period)
);
CREATE INDEX quest_pending_rewards ON quest_journal(user_id) WHERE status='claimed' AND delivered=0;
CREATE TABLE quest_receipts (
    user_id BIGINT NOT NULL REFERENCES users(user_id),
    event_id TEXT NOT NULL,
    objective TEXT NOT NULL,
    PRIMARY KEY (user_id,event_id,objective)
);
