"""Only the synthetic public course corpus is exposed."""

from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .core import Brief, lines, retrieve

server = FastMCP("scout")
jobs = Brief.model_validate_json(
    Path(__file__).parents[1].joinpath("samples/brief.json").read_bytes()
).jobs


@server.tool()
def evidence(job_id: str, query: str) -> list[str]:
    """Search within a course job by its public ID."""
    for job in jobs:
        if job.id == job_id:
            return retrieve(lines(job.text), query)
    raise ValueError("unknown job")


if __name__ == "__main__":
    server.run(transport="stdio")
