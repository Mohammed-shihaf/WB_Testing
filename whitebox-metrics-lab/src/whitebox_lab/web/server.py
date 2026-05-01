"""HTTP entrypoint for local / container runs."""

from __future__ import annotations

import os

import uvicorn


def main() -> None:
    host = os.environ.get("WB_BIND_HOST", "0.0.0.0")

    port = int(os.environ.get("WB_BIND_PORT", "8080"))

    uvicorn.run(
        "whitebox_lab.web.main:create_application",
        factory=True,
        host=host,
        port=port,
        workers=int(os.environ.get("WB_WEB_CONCURRENCY", "1")),
    )


if __name__ == "__main__":
    main()
