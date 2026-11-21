import asyncio
import logging
import os
from pathlib import Path

import docker

from opensandbox.config import ConnectionConfig
from opensandbox.models.filesystem import WriteEntry
from opensandbox.sandbox import Sandbox

from analysis.services.metrics import analyze_metrics


logger = logging.getLogger(__name__)

JSCODE_DIR = Path(__file__).resolve().parent.parent.parent / "JSCode"
LOG_DIR = Path(os.getenv("SECCHECK_LOG_DIRECTORY", "/var/log/ndm-seccheck"))
LOG_WAIT_SECONDS = 10


def get_docker_id(container_name: str) -> str:
    """Get the full Docker ID of a container by its name."""
    client = docker.from_env()

    try:
        container = client.containers.get(container_name)
        return container.id
    finally:
        client.close()


async def wait_for_log_file(log_file: Path) -> bool:
    """Wait for the receiver to finalize the JSONL log file."""
    for _ in range(LOG_WAIT_SECONDS * 5):
        if log_file.is_file():
            return True

        await asyncio.sleep(0.2)

    return False


async def analyze_package(package: str, version: str) -> dict:
    """
    Analyze a package in a sandbox and collect its SecCheck metrics.
    """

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
    docker_id = None
    result = None

    try:
        docker_id = await asyncio.to_thread(
            get_docker_id,
            sandbox_docker_name,
        )

        await sandbox.commands.run("mkdir -p /tmp/project")

        await sandbox.files.write_files(
            [
                WriteEntry(
                    path="/tmp/project/main.js",
                    data=code,
                    mode=644,
                )
            ]
        )

        install_package = await sandbox.commands.run(
            f"cd /tmp/project && npm init -y && npm install {package}@{version}"
        )

        install_output = "".join(
            log.text for log in install_package.logs.stdout
        )
        install_errors = "".join(
            log.text for log in install_package.logs.stderr
        )

        if install_errors:
            result = {
                "status": "error",
                "stage": "installation",
                "message": install_errors,
            }
        else:
            execution = await sandbox.commands.run(
                f"node /tmp/project/main.js {package}"
            )

            output = "".join(
                log.text for log in execution.logs.stdout
            )
            errors = "".join(
                log.text for log in execution.logs.stderr
            )

            result = {
                "status": "success",
                "sandbox_docker_name": sandbox_docker_name,
                "implementation": "still in development",
                "output": output,
                "errors": errors,
                "installation_output": install_output,
            }

    except Exception as e:
        logger.exception("Sandbox analysis failed for %s@%s", package, version)

        result = {
            "status": "error",
            "message": str(e),
        }

    finally:
        try:
            await sandbox.destroy()
        except Exception:
            logger.exception("Failed to destroy sandbox %s", sandbox_docker_name)

    # Collect metrics after the sandbox has been destroyed.
    if docker_id:
        log_file = LOG_DIR / f"{docker_id}.jsonl"

        if await wait_for_log_file(log_file):
            try:
                metrics = await asyncio.to_thread(
                    analyze_metrics,
                    log_file,
                )
                result["metrics"] = metrics

            except Exception:
                logger.exception(
                    "Failed to analyze SecCheck logs for %s",
                    docker_id,
                )
                result["metrics"] = {
                    "status": "error",
                    "message": "Failed to analyze SecCheck logs.",
                }
        else:
            logger.warning("SecCheck log file not found: %s", log_file)
            result["metrics"] = {
                "status": "unavailable",
                "message": "SecCheck log file was not found.",
            }
    else:
        result["metrics"] = {
            "status": "unavailable",
            "message": "Docker container ID could not be determined.",
        }

    return result