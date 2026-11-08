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
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const dir = "/tmp/ndm-seccheck-full-test-" + process.pid;
const file = path.join(dir, "parent.txt");
const renamed = path.join(dir, "renamed.txt");

function check(condition, message) {
    if (!condition) {
        console.error("TEST_FAILED:", message);
        process.exit(1);
    }
}

// 1. Dateioperationen: erstellen, schreiben, lesen, umbenennen, löschen
fs.mkdirSync(dir);
fs.writeFileSync(file, "NDM_PARENT_FILE_TEST");

const content = fs.readFileSync(file, "utf8");
check(content === "NDM_PARENT_FILE_TEST", "Parent file read failed");

fs.renameSync(file, renamed);
check(fs.existsSync(renamed), "File rename failed");

fs.unlinkSync(renamed);
check(!fs.existsSync(renamed), "File deletion failed");

console.log("FILE_OPERATIONS: OK");

// 2. Child-Prozess mit eigenen Dateioperationen und Grandchild
const childScript = `
const fs = require("node:fs");
const { spawnSync } = require("node:child_process");

const file = "/tmp/ndm-seccheck-child-" + process.pid + ".txt";

fs.writeFileSync(file, "NDM_CHILD_FILE_TEST");
const content = fs.readFileSync(file, "utf8");

if (content !== "NDM_CHILD_FILE_TEST") process.exit(2);

fs.unlinkSync(file);

const grandchild = spawnSync("/bin/sh", [
    "-c",
    "/bin/echo NDM_GRANDCHILD_OK"
], { encoding: "utf8" });

if (grandchild.status !== 0) process.exit(3);

console.log("CHILD_FILE_OPERATIONS: OK");
console.log(grandchild.stdout.trim());
`;

const child = spawnSync(process.execPath, ["-e", childScript], {
    encoding: "utf8",
    timeout: 15000
});

check(!child.error, "Child process could not start");
check(child.status === 0, "Child process failed: " + child.stderr);
check(child.stdout.includes("NDM_GRANDCHILD_OK"), "Grandchild output missing");

console.log("CHILD_PROCESS: OK");
console.log("CHILD_OUTPUT:", child.stdout.trim());

// 3. Netzwerk: echte HTTPS-Anfrage nach außen
(async () => {
    try {
        const response = await fetch("https://example.com/", {
            signal: AbortSignal.timeout(10000)
        });

        console.log("NETWORK_STATUS:", response.status);
        console.log("NETWORK_OK:", response.ok);
        await response.arrayBuffer();
    } catch (error) {
        console.log("NETWORK_ERROR:", error.message);
        console.log("NETWORK_OK: false");
    }

    // 4. Zusätzliche Prozess- und Dateisystemprüfung
    const processCheck = spawnSync("/bin/sh", [
        "-c",
        "/bin/echo NDM_SHELL_TEST"
    ], { encoding: "utf8" });

    check(processCheck.status === 0, "Shell process failed");

    fs.rmSync(dir, { recursive: true, force: true });

    console.log("SHELL_PROCESS: OK");
    console.log("CLEANUP: OK");
    console.log("NDM_TEST_FINISHED");
})();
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
