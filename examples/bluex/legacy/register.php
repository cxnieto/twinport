<?php

declare(strict_types=1);

require_once 'config/session.php';

if (isset($_SESSION['user_id'])) {

    header("Location: feed.php");
    exit();
}

include 'config/header.php';

?>

<h2>Crear Cuenta</h2>

<?php if (isset($_GET['error'])): ?>

    <p class="error">

        <?php if ($_GET['error'] === 'exists'): ?>
            El usuario ya existe.
        <?php elseif ($_GET['error'] === 'mismatch'): ?>
            Las contraseñas no coinciden.
        <?php elseif ($_GET['error'] === 'empty'): ?>
            Todos los campos son obligatorios.
        <?php endif; ?>

    </p>

<?php endif; ?>

<form action="register_process.php" method="POST">

    <?= csrf_field() ?>

    <label>Usuario:</label>
    <input type="text" name="username" maxlength="20" required>

    <label>Contraseña:</label>
    <input type="password" name="password" required>

    <label>Confirmar Contraseña:</label>
    <input type="password" name="password2" required>

    <button type="submit">
        Registrarse
    </button>

</form>

<div class="buttons">
    <a href="index.php">Ya tengo cuenta</a>
</div>

<?php include 'config/footer.php'; ?>
