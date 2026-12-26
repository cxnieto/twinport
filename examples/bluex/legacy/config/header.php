<?php

declare(strict_types=1);

require_once __DIR__ . '/session.php';

?>

<!DOCTYPE html>
<html>

<head>
    <title>BlueX</title>
    <link rel="stylesheet" href="Style/style.css">
</head>

<body>

    <header>

        <nav>

            <a class="brand" href="feed.php">
                Blue<span class="brand-x">X</span>
            </a>

            <div class="nav-links">

                <a href="feed.php">Feed</a>

                <?php if (isset($_SESSION['user_id'])): ?>

                    <a href="create_tuit.php">Crear Tuit</a>
                    <a href="my_feed.php">My feed</a>
                    <a href="logout.php">Log out</a>

                <?php else: ?>

                    <a href="index.php">Login</a>
                    <a href="register.php">Register</a>

                <?php endif; ?>

            </div>

            <div class="nav-user">

                <?php if (isset($_SESSION['username'])): ?>

                    <span>@<?= htmlspecialchars($_SESSION['username']) ?></span>

                <?php endif; ?>

            </div>

        </nav>

    </header>

    <main>
