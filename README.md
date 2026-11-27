# mira-connect

Submit an agent job and read its status from a trusted server application. Copy the client for Python 3, PHP 8.1+ (HTTPS streams), or Node.js 20+. Each uses its runtime’s HTTP client.

Construct `MiraConnect(submit_url, status_template, token)` with trusted, configured HTTPS URLs. The status template contains `{id}`. Supply the complete generated `UID-APIKEY` from server-side secret storage. The deployed sink routes are pending confirmation.

Call `submit(id, action, args)` to POST a JSON object with `request_id`, `action`, and `args`. Supply a dictionary/object for arguments (associative array in PHP). Call `status(id)` to GET the result. Both calls return decoded JSON. Await both calls in JavaScript.

Use a unique ID of letters, digits, underscores or hyphens for each job. Retry a timed-out submission with its original ID and payload. The proposed sink contract returns the original job for a duplicate and HTTP 409 for changed input. Credit accounting belongs to the sink.

Run `python3 test_contract.py` here with all three runtimes installed. It checks the two requests per language using an ephemeral credential and loopback HTTP.
