<?php

declare(strict_types=1);

require_once 'config/session.php';

require_post();

require_once 'config/connection.php';

$username = trim($_POST['username'] ?? '');
$password = trim($_POST['password'] ?? '');

$stmt = $pdo->prepare(
    "SELECT * FROM users WHERE username = ?"
);

$stmt->execute([$username]);

$user = $stmt->fetch(PDO::FETCH_ASSOC);

if ($user && password_verify($password, $user['password'])) {

    log_in((int) $user['id'], $user['username']);

    header("Location: feed.php");
    exit();
}

header("Location: index.php?error=1");
exit();
