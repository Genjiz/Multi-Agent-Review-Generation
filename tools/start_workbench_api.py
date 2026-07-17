"""启动新的 Workbench API。"""

from __future__ import annotations

import uvicorn


def main() -> None:
    uvicorn.run(
        "apps.workbench.backend.app:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    main()
