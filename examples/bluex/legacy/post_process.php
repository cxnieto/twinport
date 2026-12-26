<?php

declare(strict_types=1);

require_once 'config/session.php';

if (!isset($_SESSION['user_id'])) {

    header("Location: index.php");
    exit();
}

require_post();

require_once 'config/connection.php';

$content = trim($_POST['content'] ?? '');
$user_id = $_SESSION['user_id'];

if (empty($content)) {

    header("Location: create_tuit.php");
    exit();
}

if (mb_strlen($content) > 140) {

    header("Location: create_tuit.php");
    exit();
}

$stmt = $pdo->prepare(
    "INSERT INTO posts (user_id, content) VALUES (?, ?)"
);

$stmt->execute([$user_id, $content]);

header("Location: feed.php");
exit();
