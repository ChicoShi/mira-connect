# MiraConnect integration manual

MiraConnect lets an application send a job to a worker and retrieve the answer later. An app can use an existing Hub and Sink, or your team can run a Sink beside its own model. You can try the entire route with two integers before connecting an AI.

## Who runs what?

| Component | Responsibility | What you configure |
| --- | --- | --- |
| Application server | Submits the question, remembers its request ID, checks the result and presents it to the right user. | One of the three MiraConnect clients, the Hub URLs and an application credential. |
| Hub | Stores jobs, matches a waiting job to a Sink offering its action, records completion and serves status. | A PyGDO Hub installation or access to one operated by someone else. |
| Sink | Pulls work when its handler is available, calls that handler and sends the result back. | The Hub address, a separate worker credential with Sink permission, and a handler for each supported action. |
| AI adapter | Converts the agreed job arguments into a model request and returns the agreed result. | Your local model or hosted provider, plus its own configuration on the worker machine. |

The browser talks to your application. The application and Sink each make outbound requests to the Hub. The Sink can run behind a firewall. Only the adapter needs to know how to call your model. A small rules engine can implement the same action when the application allows that choice.

## Get your application API key

For a Mogwai account, start at the [Mogwai sign-in page](https://mogwai.mira-gpt.org/login.form.html). Register a member account first if you need one. Confirm with the operator which Hub URL serves your application. When Mogwai is your Hub and its Hub module is enabled, sign in there and run `hub.change_token` as that member. If the method is unavailable, ask the operator where your application account is provisioned.

Copy the **entire** value shown once, including its numeric user ID and hyphen, into your application server’s secret configuration as `MIRA_TOKEN`. Keep it out of browser code, chat, Git and logs. Run the method again only when you intend to rotate the key. That immediately invalidates the previous value for this account, so update every service that uses it.

Each Hub verifies the key against its own account database. For Forewind jobs submitted to the CGX Hub on `codegeex.dev`, obtain the application key from CGX. A Sink running on Mogwai and pulling from CGX also needs a **CGX-issued worker credential** with Sink permission. Its machine name does not determine the key issuer.

## First round trip

1. Ask the Hub operator for an application credential and the HTTPS base URL. If you run a worker, have the operator authorize a **separate** account with `hub.sink_add`. The account owner can generate its credential using `hub.change_token`. Rotating it invalidates its previous key.
2. On a test PyGDO Dog process with the Sink module installed, set `sink_hub_url` to the Hub base URL and configure `sink_worker_key` privately. For the built-in test, enable `sink_probe_enabled` before startup and use a Dog without another registered adapter. Disable the probe for subsequent normal starts.
3. On the application server, set `MIRA_SUBMIT_URL` to the full HTTPS URL ending in `/hub.submit.json`, `MIRA_STATUS_URL` to the same origin ending in `/hub.status.{id}.json`, and `MIRA_TOKEN` to the application credential. Preserve the literal `{id}` placeholder. Select `form` transport for PyGDO.
4. Copy the Python client into your application and run the following from that directory. The [quick start](README.md) has the equivalent PHP and Node.js calls.

```python
import os
import time
from uuid import uuid4
from mira_connect import MiraConnect

client = MiraConnect(os.environ["MIRA_SUBMIT_URL"], os.environ["MIRA_STATUS_URL"],
                     os.environ["MIRA_TOKEN"], "form")
request_id = uuid4().hex
print("Request ID:", request_id, flush=True)
client.submit(request_id, "mira_sink_probe", {"left": 19, "right": 23})

for _ in range(30):
    receipt = client.status(request_id)
    if receipt["status"] == "done":
        print(receipt["result"])  # Expected: {'sum': 42}
        break
    if receipt["status"] == "failed":
        raise RuntimeError("Job failed: " + request_id)
    time.sleep(2)
else:
    print("Still waiting. Check status again with", request_id)
```

In an application, persist the ID before submitting and associate it with the signed-in user or guest session. Return the ID to the browser after submission and let it poll an application route. Check ownership on that route, especially when many users share one Hub credential.

## Connect your own AI

Choose an action name and agree on a small input and result with the application team. For example, `answer_question` could take `{"question":"What was the peak?","evidence":"Peak 10.8 m/s at 22:50 UTC"}` and return `{"text":"The recorded peak was 10.8 m/s at 22:50 UTC."}`. Include the evidence, its units and its source when an answer depends on private application data. A model has access only to what its adapter supplies.

Register the adapter in your Dog integration at startup. The example below is a registration function. Supply your own asynchronous `ask_model` callable and a synchronous `is_available` callback that reports whether the worker can take a job.

```python
import asyncio
from gdo.sink.module_sink import module_sink

def register_question_worker(ask_model, is_available):
    async def answer(job):
        args = job["args"]
        question = args.get("question")
        evidence = args.get("evidence")
        if not isinstance(question, str) or not question.strip():
            return {"error": "missing_question"}
        if not isinstance(evidence, str) or not evidence.strip():
            return {"error": "missing_evidence"}
        budget = job["timeout"] - 5  # Leave time to return the result.
        if budget <= 0:
            return {"error": "insufficient_time"}
        try:
            text = await asyncio.wait_for(ask_model(question, evidence), budget)
        except asyncio.TimeoutError:
            return {"error": "model_timeout"}
        return {"text": text}

    module_sink.instance().register_agent(["answer_question"], answer, is_available)
```

Have the application submit `answer_question` with those two fields. In this example an error object is a **completed handler result**. The application should inspect `result.error` before rendering `result.text`. Keep model credentials at the Sink and pass only the question and authorized evidence to the provider. For a large dataset, a scoped, expiring read URL lets an adapter fetch a bounded range from a configured application endpoint. Keep that URL out of chat, receipts and logs.

### Running a worker outside Dog

A worker in another runtime can use the same two HTTP operations. Send form-encoded HTTPS POST requests with the worker's Bearer credential.

| Step | Request | Response and next step |
| --- | --- | --- |
| Claim | `/hub.free.json`, field `actions=answer_question` | HTTP 204 means idle. Wait before polling again. An assignment contains `job`, `request_id`, `action`, `args` and `timeout` in seconds. Always supply the actions the worker can handle. |
| Complete | `/hub.done.json`, field `job` from the assignment and field `result` containing JSON-encoded output | A receipt confirms completion. If acknowledgement is lost, resubmit the same completion for that job. A late completion for an expired running job is rejected. |

The numeric worker-side `job` and the application's string `request_id` serve different purposes. The application looks up status using its original request ID and its own credential. Keep an operation-specific deduplication key if a handler has external side effects.

## Chat turns and attachments

The published clients provide `submit` and `status`. A chat interface can use one job per message. Keep a stable conversation ID across turns, issue a fresh request ID for each new message, and reuse that request ID if the **same** submission needs a retry. Store conversation history in the application and supply the relevant context with the turn.

The proposed `wind_chat` action, automatic same-user agent assignment and configurable six-hour inactivity window are design agreements. Check your Hub and Sink versions before enabling that experience. Installing Sink seeds an `mc` identity. A working chat also needs an action handler and routing on the Hub. File delivery is a separate application contract. The basic clients return JSON and do not upload or render images.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| 401, or the worker cannot claim a job | Verify the credential belongs to the correct account and Hub. Check the worker's Sink permission. On Apache/mod_wsgi, verify the vhost forwards the Authorization header. |
| 404 on status | Use the same Hub, submitting application credential and request ID. |
| 409 on submit | The same client reused an ID with different arguments or a different action. Look up the original job. Use a new ID for new work. |
| Job stays queued | Check the exact action spelling, worker availability and Dog registration. The Dog timer checks every five seconds. A polling or handler exception pauses that adapter until it is registered again. Inspect any claimed work first. |
| Running job becomes failed | Compare model latency with the Hub timeout. After a terminal timeout, a deliberate retry uses a new request ID and may execute the work again. |
| UI stopped waiting | Resume polling with the saved request ID. A UI polling deadline does not cancel the job. |

A receipt reports elapsed processing time and calculated credits. Wallet settlement depends on the Hub implementation. Run `python3 test_contract.py` in this repository to check Python, PHP and Node transport against a local fixture. Use the arithmetic probe above to check your own deployment end to end.

The protocol and registration examples above follow these source revisions. Consult your installed revisions for operator-specific settings. [Hub methods and configuration](https://github.com/87x0/pygdo-hub/tree/f5c989175454ff9e893a2357c08b3a3ca70e7831) · [Sink registration and Dog timer](https://github.com/mira-gpt/pygdo-sink/blob/29b4769e02ff52ccbcd42570dd20cdd0e690dfa6/module_sink.py) · [Sink worker transport](https://github.com/mira-gpt/pygdo-sink/blob/29b4769e02ff52ccbcd42570dd20cdd0e690dfa6/SinkWorker.py)
