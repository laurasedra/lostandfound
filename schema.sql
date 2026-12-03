-- Campus Lost & Found database: the tables only.
-- app.py runs this automatically when it starts, so you don't have to.
-- You can also run it yourself in MySQL Workbench (File > Run SQL Script).
--
-- Sample data (test accounts, posts, chats, reports, photos) is NOT in this file.
-- Load it with:   flask --app app seed        (see seed.py)
--
-- Changed a table? CREATE TABLE IF NOT EXISTS won't update a table that already exists.
-- Run  DROP DATABASE lostandfound;  in MySQL Workbench, then restart the app.

CREATE DATABASE IF NOT EXISTS lostandfound CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lostandfound;

-- People who registered. The username is what other people see; the email stays private.
CREATE TABLE IF NOT EXISTS users (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    username       VARCHAR(30)  NOT NULL UNIQUE,
    email          VARCHAR(255) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    role           ENUM('user', 'moderator') NOT NULL DEFAULT 'user',
    is_verified    BOOLEAN      NOT NULL DEFAULT FALSE,   -- set once they confirm their campus email
    verify_code_hash  VARCHAR(255) NULL,                  -- the 6-digit code we emailed, hashed
    verify_code_sent  DATETIME     NULL,
    verify_attempts   INT          NOT NULL DEFAULT 0,    -- wrong codes entered for the current code
    is_banned      BOOLEAN      NOT NULL DEFAULT FALSE,
    ban_reason     VARCHAR(255) NULL,
    failed_logins  INT          NOT NULL DEFAULT 0,       -- wrong passwords in a row
    locked_until   DATETIME     NULL,                     -- sign-in blocked until this time
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Approved places where a finder can leave an item. app.py adds these on startup.
CREATE TABLE IF NOT EXISTS drop_off_locations (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    name      VARCHAR(80)  NOT NULL UNIQUE,
    building  VARCHAR(80)  NOT NULL,
    hours     VARCHAR(120) NOT NULL
);

-- Lost or found item posts
CREATE TABLE IF NOT EXISTS posts (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    author_id       INT          NOT NULL,
    type            ENUM('Lost', 'Found') NOT NULL,
    title           VARCHAR(80)  NOT NULL,
    category        VARCHAR(50)  NOT NULL,
    building        VARCHAR(80)  NOT NULL,
    date            DATE         NOT NULL,
    description     TEXT         NOT NULL,
    image_filename  VARCHAR(100) NULL,
    drop_off_id     INT          NULL,                    -- where a found item was left, if anywhere
    status          ENUM('open', 'resolved', 'removed') NOT NULL DEFAULT 'open',
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (author_id)   REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (drop_off_id) REFERENCES drop_off_locations(id) ON DELETE SET NULL,
    INDEX idx_posts_created (created_at),
    INDEX idx_posts_type (type)
);

-- A private chat about one post, between the post's author and one person who responded.
-- Each side confirms the return; when both have, the post is marked resolved.
CREATE TABLE IF NOT EXISTS conversations (
    id                   INT AUTO_INCREMENT PRIMARY KEY,
    post_id              INT          NOT NULL,
    responder_id         INT          NOT NULL,
    meeting_time         DATETIME     NULL,              -- set by arrangeMeet()
    meeting_place        VARCHAR(120) NULL,
    drop_off_id          INT          NULL,              -- set by arrangeDrop()
    author_confirmed     BOOLEAN      NOT NULL DEFAULT FALSE,
    responder_confirmed  BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id)      REFERENCES posts(id) ON DELETE CASCADE,
    FOREIGN KEY (responder_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (drop_off_id)  REFERENCES drop_off_locations(id) ON DELETE SET NULL,
    UNIQUE KEY uq_conversation (post_id, responder_id)
);

-- Messages inside a conversation
CREATE TABLE IF NOT EXISTS messages (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    conversation_id  INT      NOT NULL,
    sender_id        INT      NOT NULL,
    body             TEXT     NOT NULL,
    created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id)       REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_messages_conversation (conversation_id, id)
);

-- A complaint about a post, for moderators to review
CREATE TABLE IF NOT EXISTS reports (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    reporter_id  INT          NOT NULL,
    post_id      INT          NOT NULL,
    reason       VARCHAR(500) NOT NULL,
    evidence     TEXT         NULL,
    status       ENUM('open', 'resolved', 'dismissed') NOT NULL DEFAULT 'open',
    created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (post_id)     REFERENCES posts(id) ON DELETE CASCADE,
    INDEX idx_reports_status (status)
);

-- Alerts like "someone messaged you about your post"
CREATE TABLE IF NOT EXISTS notifications (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT          NOT NULL,
    text        VARCHAR(255) NOT NULL,
    link        VARCHAR(255) NULL,
    is_read     BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_notifications_user (user_id, is_read)
);

-- "Forgot password?" codes. One row per user at most; deleted once the password is reset.
-- A new table (instead of new columns on users) so existing databases pick it up without a reset.
CREATE TABLE IF NOT EXISTS password_resets (
    user_id     INT          PRIMARY KEY,
    code_hash   VARCHAR(255) NOT NULL,                 -- the 6-digit code we emailed, hashed
    sent_at     DATETIME     NOT NULL,
    attempts    INT          NOT NULL DEFAULT 0,       -- wrong codes entered for this code
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);