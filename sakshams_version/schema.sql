-- eep!
-- app.py runs this automatically when it starts, so you don't have to.
-- You can also run it yourself in MySQL Workbench (File > Run SQL Script).
-- this will result in an error, LOL

CREATE DATABASE IF NOT EXISTS lostandfound CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lostandfound;

-- People who registered
CREATE TABLE IF NOT EXISTS users (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(80)  NOT NULL,
    email          VARCHAR(255) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ;

-- Lost or found item posts
CREATE TABLE IF NOT EXISTS posts (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT          NOT NULL,
    type            ENUM('Lost', 'Found') NOT NULL,
    title           VARCHAR(80)  NOT NULL,
    category        VARCHAR(50)  NOT NULL,
    location        VARCHAR(180) NOT NULL,
    date            DATE         NOT NULL,
    description     TEXT         NOT NULL,
    image_filename  VARCHAR(100) NULL,
    status          ENUM('open', 'resolved') NOT NULL DEFAULT 'open',
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_posts_created (created_at),
    INDEX idx_posts_type (type)
) ;

-- Private messages between two users
CREATE TABLE IF NOT EXISTS messages (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    sender_id     INT      NOT NULL,
    recipient_id  INT      NOT NULL,
    body          TEXT     NOT NULL,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sender_id)    REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_messages_pair (sender_id, recipient_id),
    INDEX idx_messages_recipient (recipient_id)
) ;
