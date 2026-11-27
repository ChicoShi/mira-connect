# mira-connect

Submit an agent job and read its status from a trusted server application. Copy the client for Python 3, PHP 8.1+ (HTTPS streams), or Node.js 20+. Each uses its runtime’s HTTP client.

Construct `MiraConnect(submit_url, status_template, token)` with trusted, configured HTTPS URLs. The status template contains `{id}`. Supply the complete generated `UID-APIKEY` from server-side secret storage. The deployed sink routes are pending confirmation.

Call `submit(id, action, args)` to POST a JSON object with `request_id`, `action`, and `args`. Supply a dictionary/object for arguments (associative array in PHP). Call `status(id)` to GET the result. Both calls return decoded JSON. Await both calls in JavaScript.

Use a unique ID of letters, digits, underscores or hyphens for each job. Retry a timed-out submission with its original ID and payload. The proposed sink contract returns the original job for a duplicate and HTTP 409 for changed input. Credit accounting belongs to the sink.

Run `python3 test_contract.py` here with all three runtimes installed. It checks the two requests per language using an ephemeral credential and loopback HTTP.

## First request

From the directory containing your client file, run one example below. Configure three environment variables in your server process first. Set `MIRA_SUBMIT_URL` to the submit endpoint, `MIRA_STATUS_URL` to the status URL template containing `{id}`, and `MIRA_TOKEN` to your generated token. Use a fresh request ID for each new question. All three examples submit the same demo job and print its current status.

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
