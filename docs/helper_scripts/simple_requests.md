# Simple Requests
This script is designed to make simple requests to the NDM backend API.

## Requirements
- Python 3.8 or higher
- environment setup (see [Installation](../../README.md#installation))

## Usage
To use the script, you can use uv:
(windows)
```bash
uv run .\help_scripts\simple_request.py
```
(macOS/Linux)
```bash
uv run ./help_scripts/simple_request.py
```

Then you can follow the instructions in the terminal to make requests to the NDM backend API.

## Settings
To change the ndm backend API URL, you can set the `BASE_URL` variable in the script. The default value is `https://api.ndm-cli.dev`.
