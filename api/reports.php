<?php
declare(strict_types=1);
// PHP 8.2+. Storage must be provisioned outside all public document roots.
ini_set('display_errors', '0');
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

function reply(int $status, array $body): never {
    http_response_code($status);
    echo json_encode($body, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE);
    exit;
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    reply(405, ['error' => 'Nepovolená metoda.']);
}
if (strtolower(trim(explode(';', $_SERVER['CONTENT_TYPE'] ?? '')[0])) !== 'application/json'
    || ($_SERVER['HTTP_X_NSESSS_REPORT'] ?? '') !== '1'
    || ($_SERVER['HTTP_SEC_FETCH_SITE'] ?? 'same-origin') !== 'same-origin') {
    reply(403, ['error' => 'Nepovolený požadavek.']);
}
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '') {
    $parts = parse_url($origin);
    $originHost = strtolower(($parts['host'] ?? '') . (isset($parts['port']) ? ':' . $parts['port'] : ''));
    if ($originHost !== strtolower($_SERVER['HTTP_HOST'] ?? '')) reply(403, ['error' => 'Nepovolený původ požadavku.']);
}
$raw = file_get_contents('php://input', false, null, 0, 40001);
if ($raw === false || strlen($raw) > 40000) reply(413, ['error' => 'Hlášení je příliš dlouhé.']);
$data = json_decode($raw, true);
if (!is_array($data)) reply(400, ['error' => 'Neplatná data.']);
function validText(mixed $value, int $max, bool $required = false): string {
    if (!is_string($value)) reply(422, ['error' => 'Neplatné textové pole.']);
    $value = trim($value);
    $length = preg_match_all('/./us', $value);
    if ($length === false || $length > $max || ($required && $value === '')) reply(422, ['error' => 'Zkontrolujte délku a vyplnění polí.']);
    return $value;
}
$types = ['transcription','formatting','methodology','link','technical','suggestion','other'];
$type = validText($data['type'] ?? '', 32, true);
if (!in_array($type, $types, true)) reply(422, ['error' => 'Neplatný typ hlášení.']);
$edition = validText($data['edition'] ?? '', 80);
if ($edition !== '') {
    $editions = json_decode((string)file_get_contents(__DIR__ . '/../data/editions.json'), true);
    if (!is_array($editions) || !in_array($edition, array_column($editions, 'id'), true)) reply(422, ['error' => 'Neznámé vydání.']);
}
$email = validText($data['email'] ?? '', 254);
if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) reply(422, ['error' => 'Neplatný e-mail.']);
$targetType = validText($data['targetType'] ?? '', 40);
$targetId = validText($data['targetId'] ?? '', 200);
if ($targetType !== '' && !in_array($targetType, ['chapter','chapter-section','requirement','definition','appendix','methodology'], true)) reply(422, ['error' => 'Neplatný typ prvku.']);
$report = [
    'type' => $type, 'edition' => $edition, 'targetType' => $targetType, 'targetId' => $targetId,
    'affected' => validText($data['affected'] ?? '', 300),
    'title' => validText($data['title'] ?? '', 150, true),
    'description' => validText($data['description'] ?? '', 5000, true),
    'email' => $email
];
if (validText($data['website'] ?? '', 200) !== '') reply(422, ['error' => 'Neplatné hlášení.']);

$configuredDir = getenv('NSESSS_REPORT_DIR');
$dir = $configuredDir ? realpath($configuredDir) : false;
$root = realpath($_SERVER['DOCUMENT_ROOT'] ?? '');
if (!$dir || !$root || $dir === $root || str_starts_with($dir . '/', $root . '/') || !is_dir($dir) || !is_writable($dir)) {
    reply(503, ['error' => 'Příjem hlášení je dočasně nedostupný.']);
}
umask(0077);
$lock = @fopen($dir . '/rate.json', 'c+');
if (!$lock || !flock($lock, LOCK_EX)) reply(503, ['error' => 'Příjem hlášení je dočasně nedostupný.']);
$rates = json_decode(stream_get_contents($lock) ?: '{}', true) ?: [];
$now = time();
$rates = array_filter($rates, fn($row) => is_array($row) && ($row['until'] ?? 0) > $now);
$key = hash('sha256', (string)($_SERVER['REMOTE_ADDR'] ?? 'unknown'));
$row = $rates[$key] ?? ['count' => 0, 'until' => $now + 3600];
if ($row['count'] >= 10) {
    flock($lock, LOCK_UN); fclose($lock);
    header('Retry-After: ' . max(1, $row['until'] - $now));
    reply(429, ['error' => 'Příliš mnoho hlášení. Zkuste to později.']);
}
$id = bin2hex(random_bytes(12));
$report = ['id' => $id, 'createdAt' => gmdate('c'), 'status' => 'new'] + $report;
$file = @fopen($dir . '/' . $id . '.json', 'x');
$encoded = json_encode($report, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
if (!$file || $encoded === false || fwrite($file, $encoded . "\n") !== strlen($encoded . "\n")) {
    if ($file) fclose($file);
    flock($lock, LOCK_UN); fclose($lock);
    reply(503, ['error' => 'Hlášení se nepodařilo uložit.']);
}
fclose($file);
$row['count']++; $rates[$key] = $row;
rewind($lock); ftruncate($lock, 0); fwrite($lock, json_encode($rates)); fflush($lock);
flock($lock, LOCK_UN); fclose($lock);
reply(201, ['id' => $id]);
