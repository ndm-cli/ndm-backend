import asyncio
import logging
import os
import shlex
from pathlib import Path

import docker
from django.conf import settings
from opensandbox.config import ConnectionConfig
from opensandbox.models.filesystem import WriteEntry
from opensandbox.sandbox import Sandbox

from analysis.services.metrics import analyze_metrics

logger = logging.getLogger(__name__)

JSCODE_DIR = Path(__file__).resolve().parent.parent.parent / "JSCode"
LOG_DIR = settings.LOG_DIR
LOG_WAIT_SECONDS = settings.LOG_WAIT_SECONDS
DELETE_LOGS = settings.DELETE_LOGS
COLLECTOR_MODE = settings.COLLECTOR_MODE

if COLLECTOR_MODE:
    REGISTRY_ADDRESS = settings.REGISTRY_ADDRESS


def get_docker_id(container_name: str) -> str:
    """Get the full Docker ID of a container by its name."""
    client = docker.from_env()

    try:
        container = client.containers.get(container_name)
        return container.id
    finally:
        client.close()

def attach_to_network(container_id: str, network_name: str) -> None:
    """Attach a container to an additional Docker network if not already attached."""
    client = docker.from_env()
    try:
        network = client.networks.get(network_name)
        container = client.containers.get(container_id)
        connected_ids = {
            net.get("ID") for net in container.attrs.get("NetworkSettings", {}).get("Networks", {}).values()
        }
        if network.id not in connected_ids:
            network.connect(container)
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
    The package runs as an unprivileged user and cannot modify the root-owned runner.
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
        logger.info("Sandbox created: %s", sandbox_docker_name)

        await asyncio.sleep(3)

        docker_id = get_docker_id(sandbox_docker_name)

        '''
        node_network = os.environ.get("SANDBOX_NODE_NETWORK", "ndm-test_node-network")
        if COLLECTOR_MODE and REGISTRY_ADDRESS != "https://registry.npmjs.org":
            try:
                await asyncio.to_thread(attach_to_network, docker_id, node_network)
                logger.info("Attached %s to network %s", sandbox_docker_name, node_network)
            except Exception:
                logger.exception(
                    "Failed to attach %s to network %s",
                    sandbox_docker_name,
                    node_network,
                )
        '''


        # Prepare directories and permissions.
        await sandbox.commands.run(
            "mkdir -p /opt/ndm /tmp/project "
            "&& chown root:root /opt/ndm "
            "&& chmod 0755 /opt/ndm "
            "&& chown node:node /tmp/project "
            "&& chmod 0755 /tmp/project"
        )

        # Write the runner outside the npm project.
        await sandbox.files.write_files(
            [
                WriteEntry(
                    path="/opt/ndm/main.js",
                    data=code,
                    mode=444,
                )
            ]
        )

        # Enforce ownership and permissions after writing.
        await sandbox.commands.run(
            "chown root:root /opt/ndm/main.js && chmod 0444 /opt/ndm/main.js && chmod 0555 /opt/ndm"
        )

        if REGISTRY_ADDRESS != "https://registry.npmjs.org":
            await sandbox.commands.run(f"npm config set registry {REGISTRY_ADDRESS}")

        # Safely quote external arguments.
        safe_package = shlex.quote(package)
        safe_version = shlex.quote(version)

        registry_flag = (
            f" --registry {shlex.quote(REGISTRY_ADDRESS)}"
            if REGISTRY_ADDRESS != "https://registry.npmjs.org"
            else ""
        )

        install_command = (
            f"cd /tmp/project && npm init -y && "
            f"npm install {safe_package}@{safe_version}{registry_flag} --no-audit --no-fund"
        )

        install = await sandbox.commands.run(
            f"su -s /bin/sh -c {shlex.quote(install_command)} node"
        )

        install_stdout = "".join(log.text for log in install.logs.stdout)
        install_stderr = "".join(log.text for log in install.logs.stderr)
        install_exit = getattr(install, "exit_code", None)

        logger.info(
            "Install finished for %s@%s (exit=%s, stderr_len=%d)",
            package,
            version,
            install_exit,
            len(install_stderr),
        )
        if install_stderr:
            logger.warning("Install stderr for %s@%s: %s", package, version, install_stderr[:1000])

        # Nur bei echtem Exit-Code != 0 abbrechen (falls exit_code vorhanden)
        if install_exit is not None and install_exit != 0:
            result = {
                "status": "error",
                "stage": "installation",
                "exit_code": install_exit,
                "message": install_stderr or install_stdout,
            }
        else:
            execution_command = f"cd /tmp/project && node /opt/ndm/main.js {safe_package}"
            execution = await sandbox.commands.run(
                f"su -s /bin/sh -c {shlex.quote(execution_command)} node"
            )
            exec_stdout = "".join(log.text for log in execution.logs.stdout)
            exec_stderr = "".join(log.text for log in execution.logs.stderr)
            exec_exit = getattr(execution, "exit_code", None)

            logger.info(
                "Execution finished for %s@%s (exit=%s, stdout_len=%d, stderr_len=%d)",
                package,
                version,
                exec_exit,
                len(exec_stdout),
                len(exec_stderr),
            )

            result = {
                "status": "success" if (exec_exit in (None, 0)) else "error",
                "stage": "execution",
                "install_exit_code": install_exit,
                "exec_exit_code": exec_exit,
                "install_had_stderr": bool(install_stderr.strip()),
                "errors": len(execution.logs.stderr),
                "implementation": "still in development",
            }


    except Exception as e:
        logger.exception(
            "Sandbox analysis failed for %s@%s",
            package,
            version,
        )

        result = {
            "status": "error",
            "message": str(e),
        }

    finally:
        try:
            await sandbox.destroy()
        except Exception:
            logger.exception(
                "Failed to destroy sandbox %s",
                sandbox_docker_name,
            )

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
            finally:
                if COLLECTOR_MODE:
                    new_name = LOG_DIR / f"{package}@{version}.jsonl"
                    os.rename(log_file, new_name)
                    logger.info("saving logs to %s", new_name)

                if DELETE_LOGS or COLLECTOR_MODE:
                    try:
                        log_file.unlink(missing_ok=True)
                    except Exception:
                        logger.exception("Failed to delete log file %s", log_file)
        else:
            logger.warning(
                "SecCheck log file not found: %s",
                log_file,
            )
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
