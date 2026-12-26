<?php

declare(strict_types=1);

require_once 'config/session.php';

if (!isset($_SESSION['user_id'])) {

    header("Location: index.php");
    exit();
}

include 'config/header.php';

?>

<h2>Crear Tuit</h2>

<form id="tuit-form" action="post_process.php" method="POST">

    <?= csrf_field() ?>

    <label>¿Qué estás pensando?</label>

    <textarea
        id="content"
        name="content"
        rows="4"
        required></textarea>

    <p id="counter">140</p>

    <button type="submit">
        Publicar
    </button>

</form>

<script src="js/script.js"></script>

<?php include 'config/footer.php'; ?>
