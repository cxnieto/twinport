<?php

declare(strict_types=1);

require_once 'config/session.php';

require_post();

require_once 'config/connection.php';

$username = trim($_POST['username'] ?? '');
$password = trim($_POST['password'] ?? '');
$password2 = trim($_POST['password2'] ?? '');

if (empty($username) || empty($password) || empty($password2)) {

    header("Location: register.php?error=empty");
    exit();
}

if ($password !== $password2) {

    header("Location: register.php?error=mismatch");
    exit();
}

$stmt = $pdo->prepare(
    "SELECT id FROM users WHERE username = ?"
);

$stmt->execute([$username]);

if ($stmt->fetch(PDO::FETCH_ASSOC)) {

    header("Location: register.php?error=exists");
    exit();
}

$hash = password_hash($password, PASSWORD_DEFAULT);

$stmt = $pdo->prepare(
    "INSERT INTO users (username, password) VALUES (?, ?)"
);

$stmt->execute([$username, $hash]);

log_in((int) $pdo->lastInsertId(), $username);

header("Location: feed.php");
exit();
