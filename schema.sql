-- Campus Lost & Found database.
-- app.py runs this automatically when it starts, so you don't have to.
-- You can also run it yourself in MySQL Workbench (File > Run SQL Script).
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

-- ============================================================================
-- Seed data adapted from the Database/ folder.
-- Added only; no existing CREATE TABLE statements were changed or removed.
-- All INSERT statements use INSERT IGNORE so db.init_db() can run on every
-- startup without failing on duplicate keys.
--
-- TEST ACCOUNTS (copy/paste these email + password to sign in):
--   Eric    (admin/moderator) : elee30@oldwestbury.edu   / password123
--   Saksham (user)            : sgupta4@oldwestbury.edu  / password123
--   Enamul  (staff/moderator) : eahsan@oldwestbury.edu   / password123
--   Laura   (admin/moderator) : lsedra@oldwestbury.edu   / password123
--   Ajmayeen(staff/moderator) : aabrar1@oldwestbury.edu  / password123
--   Vraj    (user)            : vpatel12@oldwestbury.edu / password123
--
-- SEED ACCOUNTS (ids 1-63, all password123, sign in with EMAIL + password123):
--   alice_j   : alice.johnson@email.com        dan_p   : dan.perez@email.com
--   bob_s     : bob.smith@email.com            elena_r : elena.roberts@email.com
--   carol_d   : carol.davis@email.com          felix_t : felix.turner@email.com
--   david_w   : david.wilson@email.com         gina_p  : gina.phillips@email.com
--   eva_m     : eva.martinez@email.com         ian_c   : ian.campbell@email.com
--   frank_a   : frank.anderson@email.com       judy_p  : judy.parker@email.com
--   grace_t   : grace.taylor@email.com         kyle_e  : kyle.evans@email.com
--   henry_t   : henry.thomas@email.com         laura_e : laura.edwards@email.com
--   iris_m    : iris.moore@email.com           matt_c  : matt.collins@email.com
--   jack_j    : jack.jackson@email.com         nora_s  : nora.stewart@email.com
--   karen_w   : karen.white@email.com          owen_s  : owen.sanchez@email.com
--   leo_h     : leo.harris@email.com           paige_m : paige.morris@email.com
--   mia_c     : mia.clark@email.com            rex_r   : rex.rogers@email.com
--   nick_l    : nick.lewis@email.com           sue_r   : sue.reed@email.com
--   olivia_r  : olivia.robinson@email.com      tom_c   : tom.cook@email.com
--   paul_w    : paul.walker@email.com          vera_m  : vera.morgan@email.com
--   quinn_h   : quinn.hall@email.com           will_b  : will.bell@email.com
--   rita_y    : rita.young@email.com           xena_m  : xena.murphy@email.com
--   sam_k     : sam.king@email.com             yuri_b  : yuri.bailey@email.com
--   tina_w    : tina.wright@email.com          zoe_r   : zoe.rivera@email.com
--   uma_l     : uma.lopez@email.com            alan_c  : alan.cook@email.com
--   victor_h  : victor.hill@email.com
--   wendy_s   : wendy.scott@email.com
--   xavier_g  : xavier.green@email.com
--   yvonne_a  : yvonne.adams@email.com
--   zach_b    : zach.baker@email.com
--   abby_n    : abby.nelson@email.com
--   ben_c     : ben.carter@email.com
--   chloe_m   : chloe.mitchell@email.com
--   staff_one : staff.one@lostfound.org        staff_four : staff.four@lostfound.org
--   staff_two : staff.two@lostfound.org        staff_five : staff.five@lostfound.org
--   staff_three: staff.three@lostfound.org     staff_six  : staff.six@lostfound.org
--   staff_seven: staff.seven@lostfound.org     staff_eight: staff.eight@lostfound.org
--   staff_nine : staff.nine@lostfound.org      staff_ten  : staff.ten@lostfound.org
--   admin_one  : admin.one@lostfound.org       admin_two  : admin.two@lostfound.org
--   admin_three: admin.three@lostfound.org
--
-- All 69 seed accounts share the default password: password123
-- Sign in with EMAIL + password123 at http://127.0.0.1:5000/signin
-- account_type mapping: user -> user, staff/admin -> moderator
-- ============================================================================

-- Users (69 rows) adapted from Database/users.sql plus named test accounts.
-- All accounts share the default password: password123
-- Sign in with the email below + password123.
-- role mapping: user -> user, staff/admin -> moderator
INSERT IGNORE INTO users (id, username, email, password_hash, role, is_verified) VALUES
(1, 'alice_j', 'alice.johnson@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(2, 'bob_s', 'bob.smith@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(3, 'carol_d', 'carol.davis@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(4, 'david_w', 'david.wilson@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(5, 'eva_m', 'eva.martinez@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(6, 'frank_a', 'frank.anderson@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(7, 'grace_t', 'grace.taylor@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(8, 'henry_t', 'henry.thomas@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(9, 'iris_m', 'iris.moore@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(10, 'jack_j', 'jack.jackson@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(11, 'karen_w', 'karen.white@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(12, 'leo_h', 'leo.harris@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(13, 'mia_c', 'mia.clark@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(14, 'nick_l', 'nick.lewis@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(15, 'olivia_r', 'olivia.robinson@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(16, 'paul_w', 'paul.walker@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(17, 'quinn_h', 'quinn.hall@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(18, 'rita_y', 'rita.young@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(19, 'sam_k', 'sam.king@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(20, 'tina_w', 'tina.wright@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(21, 'uma_l', 'uma.lopez@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(22, 'victor_h', 'victor.hill@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(23, 'wendy_s', 'wendy.scott@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(24, 'xavier_g', 'xavier.green@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(25, 'yvonne_a', 'yvonne.adams@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(26, 'zach_b', 'zach.baker@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(27, 'abby_n', 'abby.nelson@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(28, 'ben_c', 'ben.carter@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(29, 'chloe_m', 'chloe.mitchell@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(30, 'dan_p', 'dan.perez@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(31, 'elena_r', 'elena.roberts@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(32, 'felix_t', 'felix.turner@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(33, 'gina_p', 'gina.phillips@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(34, 'ian_c', 'ian.campbell@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(35, 'judy_p', 'judy.parker@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(36, 'kyle_e', 'kyle.evans@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(37, 'laura_e', 'laura.edwards@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(38, 'matt_c', 'matt.collins@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(39, 'nora_s', 'nora.stewart@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(40, 'owen_s', 'owen.sanchez@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(41, 'paige_m', 'paige.morris@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(42, 'rex_r', 'rex.rogers@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(43, 'sue_r', 'sue.reed@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(44, 'tom_c', 'tom.cook@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(45, 'vera_m', 'vera.morgan@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(46, 'will_b', 'will.bell@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(47, 'xena_m', 'xena.murphy@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(48, 'yuri_b', 'yuri.bailey@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(49, 'zoe_r', 'zoe.rivera@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(50, 'alan_c', 'alan.cook@email.com', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(51, 'staff_one', 'staff.one@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(52, 'staff_two', 'staff.two@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(53, 'staff_three', 'staff.three@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(54, 'staff_four', 'staff.four@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(55, 'staff_five', 'staff.five@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(56, 'staff_six', 'staff.six@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(57, 'staff_seven', 'staff.seven@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(58, 'staff_eight', 'staff.eight@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(59, 'staff_nine', 'staff.nine@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(60, 'staff_ten', 'staff.ten@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(61, 'admin_one', 'admin.one@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(62, 'admin_two', 'admin.two@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(63, 'admin_three', 'admin.three@lostfound.org', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
-- Named test accounts (ids 64–69). Sign in with the email + password123.
(64, 'eric30', 'elee30@oldwestbury.edu', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(65, 'sgupta4', 'sgupta4@oldwestbury.edu', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE),
(66, 'eahsan', 'eahsan@oldwestbury.edu', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(67, 'lsedra', 'lsedra@oldwestbury.edu', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(68, 'aabrar1', 'aabrar1@oldwestbury.edu', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'moderator', TRUE),
(69, 'vpatel12', 'vpatel12@oldwestbury.edu', 'scrypt:32768:8:1$4A8DBAAfVUsiIFEV$3e1a3b06ef42ad9638010f3c7c82d0dd672bf15725d9d71b247c28ee2219e59875d9d1a4d250a1295257b065617e4ddd99e0e5b754de3a6c5197933aa1aa8bf9', 'user', TRUE);

-- Approved drop-off locations (adapted from app.py DROP_OFF_LOCATIONS)
INSERT IGNORE INTO drop_off_locations (name, building, hours) VALUES
('Campus Center Information Desk', 'Campus Center', 'Mon–Fri 9am–5pm'),
('Library Circulation Desk', 'Library', 'Mon–Thu 8am–10pm, Fri 8am–5pm'),
('University Police', 'Campus Center', 'Open 24/7');

-- Posts (35 rows) adapted from Database/items.sql (ids 16–35) + Database/seed.sql items (ids 1–15)
-- category mapped into CATEGORIES; building mapped from location (Library->Library, else Other);
-- status: active->open, claimed->resolved
INSERT IGNORE INTO posts (id, author_id, type, title, category, building, date, description, image_filename, drop_off_id, status) VALUES
(1, 5, 'Lost', 'Black Umbrella', 'Other', 'Library', '2026-10-01', 'Navy blue compact umbrella, wooden handle.', NULL, NULL, 'open'),
(2, 12, 'Found', 'Silver Ring', 'Keys & IDs', 'Other', '2026-10-05', 'Engraved wedding band, found near cafeteria.', NULL, NULL, 'open'),
(3, 20, 'Lost', 'Red Backpack', 'Bottles & bags', 'Other', '2026-10-10', 'North Face backpack with laptop inside.', NULL, NULL, 'open'),
(4, 3, 'Found', 'Gold Watch', 'Keys & IDs', 'Other', '2026-10-12', 'Wristwatch, stainless steel, found at gym.', NULL, NULL, 'open'),
(5, 33, 'Lost', 'Keys', 'Keys & IDs', 'Other', '2026-10-15', 'House and car keys on blue keyring.', NULL, NULL, 'open'),
(6, 8, 'Found', 'Wireless Earbuds', 'Electronics', 'Other', '2026-10-18', 'White earbuds in charging case.', NULL, NULL, 'open'),
(7, 41, 'Lost', 'Textbook: Calculus', 'Other', 'Library', '2026-10-20', 'Hardcover, name written inside cover.', NULL, NULL, 'open'),
(8, 27, 'Found', 'Sunglasses', 'Other', 'Other', '2026-10-22', 'Ray-Ban aviators, black frame.', NULL, NULL, 'open'),
(9, 14, 'Lost', 'Wallet', 'Keys & IDs', 'Other', '2026-10-25', 'Brown leather, ID and cards inside.', NULL, NULL, 'open'),
(10, 48, 'Found', 'Cycling Helmet', 'Clothing', 'Other', '2026-10-28', 'White bike helmet, size M.', NULL, NULL, 'resolved'),
(11, 19, 'Lost', 'Laptop Charger', 'Electronics', 'Other', '2026-10-30', 'USB-C 65W charger, braided cable.', NULL, NULL, 'open'),
(12, 6, 'Found', 'Water Bottle', 'Bottles & bags', 'Other', '2026-11-02', 'Stainless steel bottle with stickers.', NULL, NULL, 'open'),
(13, 44, 'Lost', 'Campus ID Card', 'Keys & IDs', 'Other', '2026-11-04', 'Student ID, photo visible.', NULL, NULL, 'open'),
(14, 30, 'Found', 'Running Shoes', 'Clothing', 'Other', '2026-11-06', 'Nike size 9, blue.', NULL, NULL, 'open'),
(15, 2, 'Lost', 'Tablet', 'Electronics', 'Other', '2026-11-08', 'iPad in purple case.', NULL, NULL, 'open'),
(16, 3, 'Lost', 'Blue Water Bottle', 'Bottles & bags', 'Other', '2026-10-03', 'Stainless steel water bottle with travel logo.', NULL, NULL, 'open'),
(17, 12, 'Found', 'Leather Wallet', 'Keys & IDs', 'Other', '2026-10-07', 'Brown leather wallet with ID and credit cards.', NULL, NULL, 'open'),
(18, 25, 'Lost', 'iPhone 13', 'Electronics', 'Library', '2026-10-09', 'Blue iPhone 13 with cracked screen protector.', NULL, NULL, 'open'),
(19, 8, 'Found', 'Nikon DSLR Camera', 'Electronics', 'Other', '2026-10-11', 'Black Nikon D3500 with 18-55mm lens kit.', NULL, NULL, 'open'),
(20, 31, 'Lost', 'Winter Coat', 'Clothing', 'Other', '2026-10-13', 'Black North Face puffer jacket, size M.', NULL, NULL, 'open'),
(21, 19, 'Found', 'Wireless Mouse', 'Electronics', 'Other', '2026-10-14', 'Logitech MX Master 3, graphite gray.', NULL, NULL, 'open'),
(22, 44, 'Lost', 'Graduation Cap', 'Clothing', 'Other', '2026-10-16', 'Black mortar cap with 2026 tassel.', NULL, NULL, 'open'),
(23, 7, 'Found', 'Compact Umbrella', 'Other', 'Other', '2026-10-17', 'Black travel umbrella, auto-open.', NULL, NULL, 'open'),
(24, 22, 'Lost', 'Scientific Calculator', 'Electronics', 'Other', '2026-10-19', 'TI-84 Plus CE, blue edition.', NULL, NULL, 'open'),
(25, 38, 'Found', 'Hiking Backpack', 'Bottles & bags', 'Other', '2026-10-21', 'Osprey Daylite backpack, teal color.', NULL, NULL, 'open'),
(26, 15, 'Lost', 'Gold Necklace', 'Keys & IDs', 'Other', '2026-10-23', '14k gold chain with small pendant.', NULL, NULL, 'open'),
(27, 29, 'Found', 'Running Shoes', 'Clothing', 'Other', '2026-10-24', 'Nike Air Pegasus, size 9, blue/white.', NULL, NULL, 'open'),
(28, 41, 'Lost', 'iPad Air', 'Electronics', 'Library', '2026-10-26', 'Space gray iPad Air with purple case.', NULL, NULL, 'open'),
(29, 11, 'Found', 'Over-ear Headphones', 'Electronics', 'Other', '2026-10-27', 'Sony WH-1000XM4, black.', NULL, NULL, 'open'),
(30, 36, 'Lost', 'Bike Lock', 'Other', 'Other', '2026-10-29', 'Kryptonite U-lock, silver.', NULL, NULL, 'open'),
(31, 20, 'Found', 'Laptop Sleeve', 'Bottles & bags', 'Other', '2026-10-31', '13-inch neoprene sleeve, charcoal.', NULL, NULL, 'open'),
(32, 47, 'Lost', 'Employee ID Badge', 'Keys & IDs', 'Other', '2026-11-01', 'Photo ID badge with access chip.', NULL, NULL, 'open'),
(33, 14, 'Found', 'Ceramic Coffee Mug', 'Other', 'Other', '2026-11-03', 'White mug with university logo.', NULL, NULL, 'open'),
(34, 33, 'Lost', 'Travel Umbrella', 'Other', 'Other', '2026-11-05', 'Navy blue compact umbrella.', NULL, NULL, 'open'),
(35, 27, 'Found', 'Aviator Sunglasses', 'Other', 'Other', '2026-11-07', 'Ray-Ban classic, gold frame.', NULL, NULL, 'open');

-- Conversations (20 rows) derived from Database/seed.sql + Database/claims.sql claim_requests
-- joined to Database/meetings.sql meetings (one conversation per approved/pending request that has a meeting).
-- Duplicate requests (1 and 5 appear in both seed.sql and meetings.sql) are kept once.
-- id=meeting_id; post_id=claim_requests.item_id; responder_id=claim_requests.claimant_user_id
INSERT IGNORE INTO conversations (id, post_id, responder_id, meeting_time, meeting_place, author_confirmed, responder_confirmed, drop_off_id) VALUES
(1, 10, 51, '2026-10-30 14:30:00', 'Lost & Found office, Room 101', TRUE, TRUE, NULL),
(2, 14, 35, '2026-11-06 11:00:00', 'Administration building lobby', FALSE, FALSE, NULL),
(5, 19, 25, '2026-10-13 15:00:00', 'Lost & Found office, Room 101', TRUE, TRUE, NULL),
(6, 25, 38, '2026-10-25 10:00:00', 'Student Center, front desk', FALSE, TRUE, NULL),
(7, 31, 40, '2026-11-03 14:00:00', 'Computer Lab 1, help desk', FALSE, FALSE, NULL),
(8, 35, 27, '2026-11-09 11:30:00', 'Courtyard, information kiosk', FALSE, FALSE, NULL),
(9, 16, 3, '2026-10-05 09:00:00', 'Gym, front office', TRUE, TRUE, NULL),
(10, 22, 44, '2026-10-18 16:00:00', 'Auditorium, lobby', TRUE, TRUE, NULL),
(11, 2, 7, '2026-10-30 14:00:00', 'Cafeteria, manager office', FALSE, FALSE, NULL),
(12, 17, 14, '2026-11-10 13:00:00', 'Lost & Found office, Room 101', FALSE, FALSE, NULL),
(13, 23, 9, '2026-11-12 10:30:00', 'Main Entrance, security desk', FALSE, FALSE, NULL),
(14, 27, 29, '2026-11-14 15:00:00', 'Track field, coach office', FALSE, FALSE, NULL),
(15, 33, 14, '2026-11-05 09:00:00', 'Break Room, supervisor desk', FALSE, FALSE, NULL),
(16, 2, 30, '2026-11-16 11:00:00', 'Cafeteria, counter', FALSE, FALSE, NULL),
(17, 11, 43, '2026-11-18 14:30:00', 'Gym, equipment room', FALSE, FALSE, NULL),
(18, 18, 25, '2026-11-20 10:00:00', 'Library, circulation desk', FALSE, FALSE, NULL),
(19, 20, 31, '2026-11-22 16:00:00', 'Bus stop shelter, Main St', FALSE, FALSE, NULL),
(20, 24, 22, '2026-11-25 09:30:00', 'Classroom 201, teacher desk', FALSE, FALSE, NULL),
(21, 26, 15, '2026-11-28 11:00:00', 'Cafeteria, table 7', FALSE, FALSE, NULL),
(22, 28, 41, '2026-11-30 14:00:00', 'Library, front desk', FALSE, FALSE, NULL);

-- Messages (24 rows) derived from Database/seed.sql messages (ids 1–4) + Database/messages.sql (ids 5–24).
-- Only messages whose request_id has a meeting are kept (conversation_id = that meeting_id).
-- Message id 15 (request_id=9) has no meeting and is skipped.
INSERT IGNORE INTO messages (id, conversation_id, sender_id, body, created_at) VALUES
(1, 1, 51, 'Hi, I found your helmet. Staff will coordinate a pickup time.', '2026-10-29 09:20:00'),
(2, 1, 51, 'Please confirm the meeting at Lost & Found office Room 101 on Oct 30 at 14:30.', '2026-10-29 09:25:00'),
(3, 11, 7, 'Any update on the silver ring claim?', '2026-10-26 16:00:00'),
(4, 2, 54, 'Your ID card claim is approved. Meeting scheduled Nov 6, 11:00 at Admin lobby.', '2026-11-05 10:10:00'),
(5, 1, 5, 'Thank you for coordinating the helmet pickup.', '2026-10-30 15:00:00'),
(6, 1, 51, 'You are welcome. Please bring a photo ID to the meeting.', '2026-10-30 15:05:00'),
(7, 11, 52, 'Your silver ring claim is still under review. We will contact you soon.', '2026-10-27 09:00:00'),
(8, 11, 7, 'Understood. Please let me know if you need any additional information.', '2026-10-27 10:15:00'),
(9, 2, 54, 'Your ID card claim has been approved. Meeting details to follow.', '2026-11-05 10:30:00'),
(10, 2, 35, 'Thank you! I will be available on November 6th.', '2026-11-05 11:00:00'),
(11, 12, 14, 'Hi, any update on my wallet claim?', '2026-10-20 14:00:00'),
(12, 12, 52, 'Your wallet claim is pending review. We will update you shortly.', '2026-10-21 09:30:00'),
(13, 5, 53, 'Your iPhone claim has been approved. Please visit Room 101 on Oct 13 at 15:00.', '2026-10-12 11:00:00'),
(14, 5, 25, 'Thank you. I will be there with my ID.', '2026-10-12 11:30:00'),
(16, 13, 9, 'I believe the black umbrella at the entrance is mine.', '2026-10-18 16:00:00'),
(17, 13, 54, 'Thank you for your message. Your claim is pending review.', '2026-10-19 09:00:00'),
(18, 6, 55, 'Your hiking backpack claim is approved. Meeting at Student Center on Oct 25 at 10:00.', '2026-10-22 10:00:00'),
(19, 6, 38, 'Great, I will bring proof of purchase.', '2026-10-22 10:45:00'),
(20, 7, 52, 'Your laptop sleeve claim is approved. Pickup at Computer Lab 1 on Nov 3 at 14:00.', '2026-11-02 14:00:00'),
(21, 8, 54, 'Your sunglasses claim is approved. Meeting at Courtyard on Nov 9 at 11:30.', '2026-11-08 11:00:00'),
(22, 9, 52, 'Your water bottle claim is approved. Pickup at Gym front office on Oct 5 at 09:00.', '2026-10-04 09:00:00'),
(23, 10, 55, 'Your graduation cap claim is approved. Meeting at Auditorium lobby on Oct 18 at 16:00.', '2026-10-17 15:30:00'),
(24, 22, 51, 'Your iPad Air claim is pending. We need additional details to verify ownership.', '2026-11-01 10:00:00');