"""Kommandozeilen-Einstiegspunkt für den Vereinsflieger-MCP-Server."""

from __future__ import annotations

import argparse
import asyncio
import os

from .client import close_client
from .server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="vereinsflieger-mcp",
        description="MCP-Server für die Vereinsflieger.de REST-API (FastMCP).",
    )
    parser.add_argument(
        "--transport",
        choices=["stdio", "http", "sse", "streamable-http"],
        default=os.environ.get("VF_MCP_TRANSPORT", "stdio"),
        help="Transportprotokoll. Standard: stdio (oder Umgebungsvariable VF_MCP_TRANSPORT).",
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("VF_MCP_HOST", "0.0.0.0"),
        help="Host-Adresse für HTTP-basierte Transporte. Standard: 0.0.0.0.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("VF_MCP_PORT", "8000")),
        help="Port für HTTP-basierte Transporte. Standard: 8000.",
    )
    args = parser.parse_args()

    try:
        if args.transport == "stdio":
            mcp.run(transport="stdio")
        else:
            mcp.run(transport=args.transport, host=args.host, port=args.port)
    finally:
        try:
            asyncio.run(close_client())
        except RuntimeError:
            pass


if __name__ == "__main__":
    main()
