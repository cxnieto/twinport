PRAGMA foreign_keys = ON;
CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, username VARCHAR(50) NOT NULL UNIQUE COLLATE NOCASE, password VARCHAR(255) NOT NULL);
CREATE TABLE posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content VARCHAR(140) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO users (username, password) VALUES ('ana', '$2y$10$taq.DO5sFbx4swFrRUkJbuNC3znsebzqv3b27jPfI.Vlbydy0jg82');
INSERT INTO posts (user_id, content, created_at) VALUES (1, 'Hola & bienvenidos', '2026-05-01 10:00:00'), (1, 'Segundo <tuit>', '2026-05-02 10:00:00');
