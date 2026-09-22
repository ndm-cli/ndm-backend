import os

from opensandbox.sandbox import Sandbox
from opensandbox.config import ConnectionConfig


async def analyze_package(package: str, version: str) -> dict:
    """
    Analyzes a package in a sandbox environment.
    :param package: The name of the package to analyze.
    :param version: The version of the package to analyze.
    :return: A dictionary containing the analysis results.
    """

    config = ConnectionConfig(
        domain="opensandbox:8090",
        api_key=os.environ["OPENSANDBOX_SERVER_API_KEY"],
    )

    sandbox = await Sandbox.create(
        "alpine",
        connection_config=config,
    )

    try:
        execution = await sandbox.commands.run('echo "HI"')

        output = "".join(
            log.text
            for log in execution.logs.stdout
        )

        return {
            "status": "success",
            "output": output,
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }

    finally:
        await sandbox.destroy()