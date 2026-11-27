<?php
declare(strict_types=1);

final class MiraConnect {
    public function __construct(
        private string $submitUrl,
        private string $statusTemplate,
        private string $token,
        private string $encoding = 'json'
    ) {
        if (!in_array($encoding, ['json', 'form'], true)) throw new InvalidArgumentException('Unknown encoding');
        if (self::origin($submitUrl) !== self::origin($statusTemplate)) {
            throw new InvalidArgumentException('Endpoints must use the same hub origin');
        }
    }

    private static function origin(string $url): array {
        $parts = parse_url($url);
        $local = ($parts['scheme'] ?? '') === 'http' && in_array($parts['host'] ?? '', ['localhost', '127.0.0.1'], true);
        if (($parts['scheme'] ?? '') !== 'https' && !$local) throw new InvalidArgumentException('HTTPS required');
        if (empty($parts['host']) || isset($parts['user']) || isset($parts['pass'])) throw new InvalidArgumentException('Invalid hub URL');
        return [$parts['scheme'], strtolower($parts['host']), $parts['port'] ?? ($local ? 80 : 443)];
    }

    private function request(string $url, ?array $body = null): mixed {
        if (self::origin($url) !== self::origin($this->submitUrl)) throw new InvalidArgumentException('Invalid hub URL');
        if (strpbrk($this->token, "\r\n") !== false) throw new InvalidArgumentException('Invalid token');
        $headers = ['Authorization: Bearer ' . $this->token, 'Accept: application/json'];
        $options = ['method' => 'GET', 'follow_location' => 0, 'timeout' => 30, 'ignore_errors' => true];
        if ($this->encoding === 'form') {
            if ($body !== null) $body['args'] = json_encode($body['args'], JSON_THROW_ON_ERROR);
            $headers[] = 'Content-Type: application/x-www-form-urlencoded';
            $options['method'] = 'POST';
            $options['content'] = http_build_query($body ?? []);
        } elseif ($body !== null) {
            $headers[] = 'Content-Type: application/json';
            $options['method'] = 'POST';
            $options['content'] = json_encode($body, JSON_THROW_ON_ERROR);
        }
        $options['header'] = $headers;
        $result = @file_get_contents($url, false, stream_context_create(['http' => $options]));
        if ($result === false) throw new RuntimeException('Request failed');
        $status = (int) explode(' ', $http_response_header[0])[1];
        if ($status < 200 || $status >= 300) throw new RuntimeException("HTTP $status", $status);
        return json_decode($result, true, 512, JSON_THROW_ON_ERROR);
    }

    private function validateId(string $id): void {
        if (!preg_match('/\A[A-Za-z0-9_-]+\z/', $id)) throw new InvalidArgumentException('Invalid request ID');
    }

    public function submit(string $id, string $action, array $args): mixed {
        $this->validateId($id);
        if ($args && array_is_list($args)) throw new InvalidArgumentException('args must be an object');
        return $this->request($this->submitUrl, ['request_id' => $id, 'action' => $action, 'args' => (object)$args]);
    }

    public function status(string $id): mixed {
        $this->validateId($id);
        return $this->request(str_replace('{id}', $id, $this->statusTemplate));
    }
}
