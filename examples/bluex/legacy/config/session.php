<?php

declare(strict_types=1);

if (session_status() === PHP_SESSION_NONE) {

    session_start([
        'cookie_httponly' => true,
        'cookie_samesite' => 'Lax',
        'use_strict_mode' => true,
    ]);
}

$_SESSION['csrf'] ??= bin2hex(random_bytes(32));

function csrf_field(): string
{
    return '<input type="hidden" name="csrf" value="' . $_SESSION['csrf'] . '">';
}

function require_post(): void
{
    if ($_SERVER['REQUEST_METHOD'] !== 'POST') {

        header("Location: feed.php");
        exit();
    }

    if (!hash_equals($_SESSION['csrf'], (string) ($_POST['csrf'] ?? ''))) {

        http_response_code(403);
        exit("La sesión expiró. Vuelve atrás y recarga la página.");
    }
}

function log_in(int $id, string $username): void
{
    session_regenerate_id(true);

    $_SESSION['user_id'] = $id;
    $_SESSION['username'] = $username;
    $_SESSION['csrf'] = bin2hex(random_bytes(32));
}
