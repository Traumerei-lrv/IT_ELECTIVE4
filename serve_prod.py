"""Single-port production server for Render and Docker deployments.

Serves the pre-built static frontend (`.web/build/client`) directly from the
Reflex ASGI backend on a single port (`$PORT`), using 1 worker so in-memory
`rx.SharedState` real-time synchronization works across all connected clients
without requiring Redis.
"""

from __future__ import annotations

import os

from reflex_base import constants
from reflex_base.environment import environment


def _configure_prod_env() -> None:
    os.environ.setdefault("GRANIAN_WORKERS", "1")
    os.environ["REFLEX_ENV_MODE"] = constants.Env.PROD.value
    os.environ[environment.REFLEX_SKIP_COMPILE.name] = "1"
    os.environ[environment.REFLEX_MOUNT_FRONTEND_COMPILED_APP.name] = "1"
    environment.REFLEX_ENV_MODE.set(constants.Env.PROD)
    environment.REFLEX_SKIP_COMPILE.set(True)
    environment.REFLEX_MOUNT_FRONTEND_COMPILED_APP.set(True)


def create_app():
    """ASGI factory that returns the Reflex backend with compiled frontend mounted."""
    _configure_prod_env()
    from ebai.ebai import app

    return app()


def main() -> None:
    _configure_prod_env()
    from reflex.utils import exec as reflex_exec

    port = int(os.environ.get("PORT", "10000"))
    host = os.environ.get("HOST", "0.0.0.0")

    if reflex_exec.should_use_granian():
        reflex_exec.run_granian_backend_prod(
            host=host,
            port=port,
            loglevel=constants.LogLevel.INFO,
            app_target="serve_prod:create_app",
        )
    else:
        reflex_exec.run_uvicorn_backend_prod(
            host=host,
            port=port,
            loglevel=constants.LogLevel.INFO,
            app_target="serve_prod:create_app",
        )


if __name__ == "__main__":
    main()
