# mira-connect

Submit a job and fetch its status from server-side Python 3, PHP 8.1+ with HTTPS streams, or Node.js 20+. Copy the client file for your language.

Set these environment variables on your server:

| Variable | Value |
| --- | --- |
| `MIRA_SUBMIT_URL` | HTTPS endpoint for submitting jobs |
| `MIRA_STATUS_URL` | HTTPS status URL containing the placeholder `{id}` |
| `MIRA_TOKEN` | Your generated `UID-APIKEY`. The client sends it in the Bearer header. |

Run one example from the client file’s directory. Use a fresh request ID for each new job. To retry a submission, reuse its ID, action and arguments. IDs accept letters, digits, underscores and hyphens. Status returns the current JSON response.

### Python

```sh
python3 - <<'PY'
import os
from mira_connect import MiraConnect

client = MiraConnect(os.environ["MIRA_SUBMIT_URL"], os.environ["MIRA_STATUS_URL"], os.environ["MIRA_TOKEN"])
client.submit("demo-1", "explain", {"turbine_id": 10})
print(client.status("demo-1"))
PY
```

### PHP

```sh
php <<'PHP'
<?php
require 'MiraConnect.php';

$client = new MiraConnect(getenv('MIRA_SUBMIT_URL'), getenv('MIRA_STATUS_URL'), getenv('MIRA_TOKEN'));
$client->submit('demo-1', 'explain', ['turbine_id' => 10]);
print_r($client->status('demo-1'));
PHP
```

### Node.js

```sh
node --input-type=module <<'JS'
import { MiraConnect } from './mira-connect.mjs';

const { MIRA_SUBMIT_URL, MIRA_STATUS_URL, MIRA_TOKEN } = process.env;
const client = new MiraConnect(MIRA_SUBMIT_URL, MIRA_STATUS_URL, MIRA_TOKEN);
await client.submit('demo-1', 'explain', { turbine_id: 10 });
console.log(await client.status('demo-1'));
JS
```

## Local test

Run `python3 test_contract.py` with all three runtimes installed. It verifies submission and status against a loopback server. Live hub routes are pending confirmation.
