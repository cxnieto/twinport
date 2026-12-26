-- setup.sql — Mini Twitter (COMP3015)
-- Esquema inferido del código fuente (config/connection.php usa dbname=mini_twitter).
-- Ejecutar en MySQL/MariaDB (XAMPP):  mysql -u root < setup.sql

CREATE DATABASE IF NOT EXISTS mini_twitter
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE mini_twitter;

CREATE TABLE IF NOT EXISTS users (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50)  NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS posts (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT          NOT NULL,
    content    VARCHAR(140) NOT NULL,
    created_at TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_posts_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
