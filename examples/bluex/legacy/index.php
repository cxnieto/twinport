<?php

declare(strict_types=1);

require_once 'config/session.php';

if (isset($_SESSION['user_id'])) {

    header("Location: feed.php");
    exit();
}

include 'config/header.php';

?>

<h2>Iniciar Sesión</h2>

<?php if (isset($_GET['error'])): ?>

    <p class="error">
        Usuario o contraseña incorrecta.
    </p>

<?php endif; ?>

<form action="login_process.php" method="POST">

    <?= csrf_field() ?>

    <label>Usuario:</label>
    <input type="text" name="username" required>

    <label>Contraseña:</label>
    <input type="password" name="password" required>

    <button type="submit">
        Entrar
    </button>

</form>

<div class="buttons">
    <a href="register.php">Crear Cuenta</a>
</div>

<?php include 'config/footer.php'; ?>
