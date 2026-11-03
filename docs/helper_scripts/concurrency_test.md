# Concurrency Test
This script is designed to test the concurrency of the NDM backend API by sending multiple requests simultaneously and measuring the response times.

## Requirements
- Python 3.8 or higher
- environment setup (see [Installation](../../README.md#installation))

## Usage
To use the script, you can use uv:
(windows)
```bash
uv run .\help_scripts\concurrency_test.py
```
(macOS/Linux)
```bash
uv run ./help_scripts/concurrency_test.py
```

Then you can follow the instructions in the terminal to start the test.

## Settings
- To change the ndm backend API URL, you can set the `BASE_URL` variable in the script. The default value is `https://api.ndm-cli.dev`.
- To change the packages and versions to test, you can modify the `PACKAGES` list in the script.
