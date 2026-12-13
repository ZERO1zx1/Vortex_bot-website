CREATE TABLE social_groups (
    group_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('guild', 'party')),
    name TEXT NOT NULL,
    treasury BIGINT NOT NULL DEFAULT 0 CHECK (treasury >= 0),
    victories INTEGER NOT NULL DEFAULT 0 CHECK (victories >= 0),
    UNIQUE (group_id, kind)
);
CREATE TABLE social_members (
    kind TEXT NOT NULL,
    user_id BIGINT NOT NULL REFERENCES users(user_id),
    group_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('leader', 'officer', 'member')),
    PRIMARY KEY (kind,user_id),
    FOREIGN KEY (group_id,kind) REFERENCES social_groups(group_id,kind) ON DELETE CASCADE
);
CREATE INDEX idx_social_members_group ON social_members(group_id);
CREATE UNIQUE INDEX idx_social_leader ON social_members(group_id) WHERE role='leader';
CREATE TABLE social_invites (
    group_id TEXT NOT NULL REFERENCES social_groups(group_id) ON DELETE CASCADE,
    target_id BIGINT NOT NULL,
    PRIMARY KEY (group_id,target_id)
);
CREATE TABLE social_ledger (
    message_id BIGINT PRIMARY KEY,
    group_id TEXT NOT NULL REFERENCES social_groups(group_id),
    actor_id BIGINT NOT NULL REFERENCES users(user_id),
    amount BIGINT NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('deposit','withdraw','raid')),
    balance_after BIGINT NOT NULL CHECK(balance_after >= 0)
);
CREATE TABLE social_contributions (
    day TEXT NOT NULL,
    kind TEXT NOT NULL,
    group_id TEXT NOT NULL REFERENCES social_groups(group_id),
    user_id BIGINT NOT NULL REFERENCES users(user_id),
    message_id BIGINT NOT NULL UNIQUE,
    PRIMARY KEY (day,kind,user_id)
);
CREATE INDEX idx_social_objective ON social_contributions(group_id,day);
CREATE TABLE social_friends (
    low_id BIGINT NOT NULL,
    high_id BIGINT NOT NULL,
    requester BIGINT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending','accepted')),
    PRIMARY KEY(low_id,high_id),
    CHECK(low_id < high_id AND requester IN (low_id,high_id))
);
CREATE TABLE social_trades (
    offer_id BIGINT PRIMARY KEY,
    seller BIGINT NOT NULL REFERENCES users(user_id),
    buyer BIGINT NOT NULL,
    item_id TEXT NOT NULL REFERENCES shop_items(item_id),
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    price BIGINT NOT NULL CHECK(price > 0),
    status TEXT NOT NULL CHECK(status IN ('pending','accepted','cancelled')),
    CHECK(seller <> buyer)
);
CREATE INDEX idx_social_incoming_trades ON social_trades(buyer,status);
CREATE INDEX idx_social_outgoing_trades ON social_trades(seller,status);
