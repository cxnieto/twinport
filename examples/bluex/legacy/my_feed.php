<?php

declare(strict_types=1);

require_once 'config/session.php';

if (!isset($_SESSION['user_id'])) {

    header("Location: index.php");
    exit();
}

require_once 'config/connection.php';

$stmt = $pdo->prepare(
    "SELECT posts.id, posts.content, posts.created_at, posts.user_id, users.username
    FROM posts INNER JOIN users ON posts.user_id = users.id
    WHERE posts.user_id = ?
    ORDER BY posts.created_at DESC"
);

$stmt->execute([$_SESSION['user_id']]);

$posts = $stmt->fetchAll(PDO::FETCH_ASSOC);

include 'config/header.php';

?>

<h2>My Feed</h2>

<?php foreach ($posts as $post): ?>

    <div class="post">

        <strong>@<?= htmlspecialchars($post['username']) ?></strong>

        <p><?= htmlspecialchars($post['content']) ?></p>

        <small><?= $post['created_at'] ?></small>

        <form class="delete-form" action="delete_post.php" method="POST" onsubmit="return confirm('¿Seguro que deseas borrar este tuit?')">

            <?= csrf_field() ?>
            <input type="hidden" name="id" value="<?= (int) $post['id'] ?>">
            <button class="delete-btn" type="submit">Borrar</button>

        </form>

    </div>

<?php endforeach; ?>

<?php include 'config/footer.php'; ?>
