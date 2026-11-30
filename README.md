# webhook outbox

Webhook Outbox is the sender-side companion to a webhook receiver. It lets scripts enqueue JSON events locally, then deliver them in a controlled batch with retry accounting. The optional signing secret is read from the environment, not written to disk.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![Runtime](https://img.shields.io/badge/runtime-standard%20library-16A34A) ![License](https://img.shields.io/badge/license-MIT-8B5CF6)

<img src="assets/flow.svg" alt="webhook-outbox animated workflow" width="100%">

## Features

- Persist outgoing events in a local JSON queue.
- Retry failed deliveries a bounded number of times and keep undelivered events.
- Attach a stable event ID and optional HMAC-SHA256 signature.
- Use explicit request timeouts and never store the HMAC secret in the queue file.

## Requirements

- Python 3.10 or newer
- No third-party runtime dependencies

## Quick start

```bash
python3 main.py enqueue https://example.com/hooks/build '{"release":"1.2.0"}'
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Project layout

- `main.py` — application and command-line interface
- `tests/test_main.py` — regression tests
- `assets/flow.svg` — animated workflow illustration

## Contributing

Include a regression test for every new behavior. Keep command output and JSON fields documented.

## License

MIT. See [LICENSE](LICENSE).
