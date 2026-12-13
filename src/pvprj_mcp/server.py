"""Local stdio entry point. The host chooses aliases, never the model."""
import argparse
import json
import re
from importlib.metadata import version
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations

from .reader import ReportError, compare, snapshot

READ = ToolAnnotations(read_only_hint=True, destructive_hint=False,
                       idempotent_hint=True, open_world_hint=False)


def configure(pairs):
    if not 1 <= len(pairs) <= 16:
        raise ReportError("Choose one to sixteen snapshots.")
    projects = {}
    for pair in pairs:
        alias, _, name = pair.partition("=")
        if alias in projects or not re.fullmatch("[a-z][a-z0-9_-]{0,31}", alias):
            raise ReportError("Invalid or duplicate alias.")
        projects[alias] = snapshot(Path(name))
    return projects


def create_server(projects):
    server = MCPServer(name="pvprj-mcp", version=version("pvprj-mcp"),
                       instructions="Read-only snapshots. Available aliases: "
                       + ", ".join(projects) + ". Restart after saving changes. "
                       "Counts cannot validate simulation or electrical safety.")

    def get(alias):
        if alias not in projects:
            raise ToolError("Unknown snapshot alias.")
        return projects[alias]

    def read(alias, section):
        data = get(alias)
        if section not in data:
            raise ToolError("Required 3D or wiring data unavailable.")
        return json.dumps(data[section], separators=(",", ":"))

    @server.tool(annotations=READ, structured_output=False)
    def pvsol_project_summary(project: str) -> str:
        """Read field counts, raw tilt and azimuth values and the load profile count by alias."""
        return read(project, "summary")

    @server.tool(annotations=READ, structured_output=False)
    def pvsol_project_files(project: str) -> str:
        """Report archive counts and section presence. Simulation file presence says nothing about validity."""
        return read(project, "files")

    @server.tool(annotations=READ, structured_output=False)
    def pvsol_inspect_saved_3d(project: str) -> str:
        """Count saved meshes, surfaces, arrays and placed module records by alias."""
        return read(project, "geometry")

    @server.tool(annotations=READ, structured_output=False)
    def pvsol_audit_saved_wiring(project: str) -> str:
        """Check recognized module identities. Layout rows are inverter, tracker, string (1-based), count."""
        return read(project, "wiring")

    @server.tool(annotations=READ, structured_output=False)
    def pvsol_compare_projects(before: str, after: str) -> str:
        """Compare two saved reports by alias. Unavailable sections are marked non-comparable."""
        return json.dumps(compare(get(before), get(after)), separators=(",", ":"))

    return server


def main():
    parser = argparse.ArgumentParser(description="Inspect explicit, trusted .pvprj snapshots over stdio.")
    parser.add_argument("--project", metavar="ALIAS=FILE", action="append", required=True)
    args = parser.parse_args()
    try:
        projects = configure(args.project)
    except Exception:
        parser.exit(2, "Cannot load snapshots. Check aliases, file type, archive limits and schema.\n")
    create_server(projects).run("stdio")


if __name__ == "__main__":
    main()
