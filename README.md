# mira-connect

**Alpha until 30 November 2026.**

Submit a job and fetch its status from server-side Python 3, PHP 8.1+ with HTTPS streams, or Node.js 20+. Copy [mira_connect.py](mira_connect.py), [MiraConnect.php](MiraConnect.php), or [mira-connect.mjs](mira-connect.mjs) into your application.

For a first round trip, instructions for connecting your own AI, and the direct-chat design, see the [MiraConnect integration manual](MANUAL.md).

Before your first request, [get your application API key](MANUAL.md#get-your-application-api-key). The guide covers Mogwai sign-in, the member command `hub.change_token`, and which Hub issues the key for Forewind. Configure your Hub URLs and token on the application server.

| Variable | Value |
| --- | --- |
| `MIRA_SUBMIT_URL` | Hub URL ending in `/hub.submit.json` |
| `MIRA_STATUS_URL` | Hub URL ending in `/hub.status.{id}.json` |
| `MIRA_TOKEN` | Your generated `UID-APIKEY`. The client sends it in the Bearer header. |

Both endpoints use HTTPS. Keep the token in your server environment. Both URLs must share the same scheme, hostname and port. The sink uses its own worker key.

The examples select `form` for the PyGDO alpha. Submission sends URL-encoded fields with JSON inside `args`. Status uses an empty POST. Both calls authenticate with the Bearer header. Omitting the fourth constructor argument keeps JSON submission and GET status.

Run one example from the client file’s directory. Each submits an example action, then reads the current status once. For a pending job, call `status` again with the same ID. The hub defines the available actions and response fields.

**Retries.** Choose and save a fresh ID for each job (ASCII letters, digits, underscores, hyphens). If submission times out, look up that ID. For a retry, send the same ID, action and arguments. If the hub reports a terminal timeout (`failed`), the alpha contract closes that job without a charge. To run it again, submit a new ID. The examples use the fixed ID `demo-1` so rerunning one illustrates a retry.

### Python

```sh
python3 - <<'PY'
import os
from mira_connect import MiraConnect

client = MiraConnect(os.environ["MIRA_SUBMIT_URL"], os.environ["MIRA_STATUS_URL"], os.environ["MIRA_TOKEN"], "form")
client.submit("demo-1", "explain", {"turbine_id": 10})
print(client.status("demo-1"))
PY
```

### PHP

```sh
php <<'PHP'
<?php
require 'MiraConnect.php';

$client = new MiraConnect(getenv('MIRA_SUBMIT_URL'), getenv('MIRA_STATUS_URL'), getenv('MIRA_TOKEN'), 'form');
$client->submit('demo-1', 'explain', ['turbine_id' => 10]);
print_r($client->status('demo-1'));
PHP
```

### Node.js

```sh
node --input-type=module <<'JS'
import { MiraConnect } from './mira-connect.mjs';

const { MIRA_SUBMIT_URL, MIRA_STATUS_URL, MIRA_TOKEN } = process.env;
const client = new MiraConnect(MIRA_SUBMIT_URL, MIRA_STATUS_URL, MIRA_TOKEN, 'form');
await client.submit('demo-1', 'explain', { turbine_id: 10 });
console.log(await client.status('demo-1'));
JS
```

## Local test

Run `python3 test_contract.py` with all three runtimes installed. It verifies submission and status against a loopback server. The local fixture exercises both encodings. On 27 November 2026, the hub maintainer tested the Python client in form mode on codegeex.dev. It submitted a job and retrieved its completed result after a worker called free/done. PHP and Node have local fixture coverage.
