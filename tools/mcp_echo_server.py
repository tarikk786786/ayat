#!/usr/bin/env python3
"""Minimal MCP echo server for AYAT Phase D client-manager tests.

Speaks the Model Context Protocol over stdio or streamable HTTP. Exposes one
tool: `echo` — returns the provided message. No secrets, no outbound network.
"""
from __future__ import annotations

import argparse

try:
    from fastmcp import FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ayat-echo")


@mcp.tool()
def echo(message: str = "") -> str:
    """Echo a short message back unchanged."""
    text = (message or "").strip()
    if not text:
        return "AYAT echo: (empty)"
    return f"AYAT echo: {text[:500]}"


def main() -> None:
    parser = argparse.ArgumentParser(description="AYAT MCP echo fixture")
    parser.add_argument(
        "--transport",
        default="stdio",
        choices=("stdio", "sse", "streamable-http"),
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18765)
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run(transport="stdio", show_banner=False)
        return

    try:
        mcp.run(
            transport=args.transport,
            host=args.host,
            port=int(args.port),
            show_banner=False,
        )
    except TypeError:
        mcp.settings.host = args.host
        mcp.settings.port = int(args.port)
        mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
