<?php

declare(strict_types=1);

require_once 'config/session.php';

if (!isset($_SESSION['user_id'])) {

    header("Location: index.php");
    exit();
}

require_post();

require_once 'config/connection.php';

$id = (int) ($_POST['id'] ?? 0);

$stmt = $pdo->prepare(
    "DELETE FROM posts WHERE id = ? AND user_id = ?"
);

$stmt->execute([$id, $_SESSION['user_id']]);

header("Location: feed.php");
exit();
