<?php

declare(strict_types=1);

$pdo = new PDO(getenv('LEGACY_DSN') ?: 'mysql:host=localhost;dbname=mini_twitter;charset=utf8mb4', getenv('LEGACY_USER') ?: 'root', getenv('LEGACY_PASSWORD') ?: '');
$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
