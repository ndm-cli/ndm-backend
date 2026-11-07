import os
from pathlib import Path

from opensandbox.sandbox import Sandbox
from opensandbox.config import ConnectionConfig
from opensandbox.models.filesystem import WriteEntry

JSCODE_DIR = Path(__file__).resolve().parent.parent.parent / "JSCode"

async def analyze_package(package: str, version: str) -> dict:
    """
    Analyzes a package in a sandbox environment.
    :param package: The name of the package to analyze.
    :param version: The version of the package to analyze.
    :return: A dictionary containing the analysis results.
    """

    # Get the JS Code
    code_file = JSCODE_DIR / "UniversalPackageRunner.js"
    code = code_file.read_text(encoding="utf-8")

    config = ConnectionConfig(
        domain="opensandbox:8090",
        api_key=os.environ["OPENSANDBOX_SERVER_API_KEY"],
    )

    sandbox = await Sandbox.create(
        "node:24-alpine",
        connection_config=config,
    )

    sandbox_docker_name = f"sandbox-{sandbox.id}"

    try:
        await sandbox.commands.run(
            "mkdir -p /tmp/project"
        )

        await sandbox.files.write_files([
            WriteEntry(
                path="/tmp/project/main.js",
                data=code,
                mode=644,
            )
        ])

        install_package = await sandbox.commands.run(
            f"cd /tmp/project && npm init -y && npm install {package}@{version}"
        )

        install_output = "".join(
            log.text
            for log in install_package.logs.stdout
        )

        install_errors = "".join(
            log.text
            for log in install_package.logs.stderr
        )

        if install_errors:
            return {
                "status": "error",
                "stage": "installation",
                "message": install_errors,
            }

        execution = await sandbox.commands.run(
            f"node /tmp/project/main.js {package}"
        )

        output = "".join(
            log.text
            for log in execution.logs.stdout
        )

        errors = "".join(
            log.text
            for log in execution.logs.stderr
        )

        return {
            "status": "success",
            "sandbox_docker_name": sandbox_docker_name,
            "implementation": "still in development",
            "output": output,
            "errors": errors,
            "installation_output": install_output,
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }

    finally:
        await sandbox.destroy()



async def run_seccheck_test() -> dict:
    config = ConnectionConfig(
        domain="opensandbox:8090",
        api_key=os.environ["OPENSANDBOX_SERVER_API_KEY"],
    )

    sandbox = await Sandbox.create(
        "node:24-alpine",
        connection_config=config,
    )

    sandbox_docker_name = f"sandbox-{sandbox.id}"

    try:
        test_command = r"""
node -e '
const fs = require("node:fs");
const { spawnSync } = require("node:child_process");

const file = "/tmp/ndm-seccheck-test.txt";

// 1. Datei schreiben
fs.writeFileSync(file, "NDM_SECCHECK_TEST");

// 2. Datei lesen
const content = fs.readFileSync(file, "utf8");
console.log("FILE_READ:", content);

// 3. Unterprozess starten
const child = spawnSync("/bin/sh", [
    "-c",
    "printf child-process-ok"
], { encoding: "utf8" });

console.log("CHILD_PROCESS:", child.stdout.trim());

if (child.status !== 0) {
    process.exit(1);
}
'
"""

        execution = await sandbox.commands.run(test_command)

        output = "".join(
            log.text for log in execution.logs.stdout
        )

        errors = "".join(
            log.text for log in execution.logs.stderr
        )

        return {
            "status": "success",
            "sandbox_docker_name": sandbox_docker_name,
            "output": output,
            "errors": errors,
        }

    except Exception as exc:
        return {
            "status": "error",
            "sandbox_docker_name": sandbox_docker_name,
            "message": str(exc),
        }

    finally:
        await sandbox.destroy()
