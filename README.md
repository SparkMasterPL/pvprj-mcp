# PVPRJ MCP

**Find wiring discrepancies in saved PV*SOL® projects before reviewing a revision.**

An independent, local, read-only Model Context Protocol server. Windows-tested with saved PV*SOL premium 2023 files. Runs without the desktop application.

A layout can have three modules and three assignments and still be wrong. The synthetic example below uses the same string length twice. The revised string repeats one module and skips another.

| Report | Before | After |
| --- | ---: | ---: |
| Placed records | 3 | 3 |
| String length | 3 | 3 |
| Unique placed modules with an assignment | 3 | 2 |
| Unassigned identities | 0 | 1 |
| Duplicate assignments | 0 | 1 |
| Wiring status | matched | review |

## Try it locally

Use Python 3.12 and Git. From PowerShell in a new directory:

```powershell
git clone https://github.com/SparkMasterPL/pvprj-mcp.git
Set-Location pvprj-mcp
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe examples/make_demo.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On Linux or macOS with Python 3.12, use the same source checkout and run:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python examples/make_demo.py
.venv/bin/python -m unittest discover -s tests -v
```

The example generator creates two small ZIP/XML fixtures in a new `demo` folder. It refuses to overwrite an existing file. They are parser fixtures only. Do not import them into engineering software.

## Connect a client

Add this entry to a client that supports stdio MCP. Replace the three absolute paths with your own. Forward slashes work in Windows JSON paths. On Unix use the virtual environment's `bin/python`.

```json
{
  "mcpServers": {
    "pvprj": {
      "command": "C:/work/pvprj-mcp/.venv/Scripts/python.exe",
      "args": [
        "-m", "pvprj_mcp.server",
        "--project", "base=C:/work/pvprj-mcp/demo/before.pvprj",
        "--project", "revision=C:/work/pvprj-mcp/demo/after.pvprj"
      ]
    }
  }
}
```

For a client using Codex TOML, add a separate server entry instead:

```toml
[mcp_servers.pvprj]
command = "C:/work/pvprj-mcp/.venv/Scripts/python.exe"
args = ["-m", "pvprj_mcp.server", "--project", "base=C:/work/pvprj-mcp/demo/before.pvprj", "--project", "revision=C:/work/pvprj-mcp/demo/after.pvprj"]
```

Restart the client. A server launched manually waits for protocol messages on stdin. It has no web interface. The generated examples are sufficient for this prompt:

> Compare base and revision with pvsol_compare_projects. Audit revision and explain how a string of length three can leave one module unassigned. State what the file cannot prove.

Expected finding: one duplicate and one missing assignment. This is a review signal only.

## Tools

| Name | Arguments | What you get |
| --- | --- | --- |
| `pvsol_project_summary` | `project` | Field counts, numeric strings for count, tilt, azimuth and number of load profiles |
| `pvsol_project_files` | `project` | Archive member count and flags for known sections, including a simulation file |
| `pvsol_inspect_saved_3d` | `project` | Mesh, surface, formation and recognized placement counts |
| `pvsol_audit_saved_wiring` | `project` | Missing, duplicate and unknown identifiers as counts, plus inverter, tracker and string layout |
| `pvsol_compare_projects` | `before`, `after` | Changed aggregate values, changed-list flags and per-section availability |

All arguments are aliases. Results are compact JSON text. A wiring row is `[inverter, tracker, string, module_count]` using 1-based positions within each parent. Nested sub-strings are included. `matched` means the recognized identity sets match without duplicates, missing IDs or empty strings. `review` flags a discrepancy. `no_modules` indicates no recognized placements or assignments. Absent sections return an error on direct inspection and `comparable: false` on comparison. Missing field counts produce a null total. A simulation file may be stale.

## Boundaries

- The host binds 1–16 distinct aliases at startup. Use short names such as `base` matching `[a-z][a-z0-9_-]{0,31}`. Save the project and restart the server to refresh a snapshot.
- Use only trusted, authorized local files. The server reads archives once, keeps numerical reports and accepts no file path from a tool call. No archive extraction, desktop control, simulation, model download, project writes or telemetry.
- Paths in process arguments may be visible to local administrators. The MCP client can forward aliases and reports to a model provider. Use neutral aliases and check client privacy settings.
- Limits per file: 128 MiB archive, 2,048 members, 8 MiB per parsed XML member, 96 XML levels, 180,000 elements per XML, 128 module fields and 512 strings. UTF-8 only. Unsupported XML, duplicate member names or a malformed configured project stop startup. See [security notes](SECURITY.md).
- This parser recognizes selected records in an unofficial schema. File revisions, other product versions and unrecognized structures may change results. Aggregate equality does not prove identical connections. Check the original design in its authoring application. No electrical compliance, yield or safety determination is provided.

## Development

See [contributing](CONTRIBUTING.md), [compatibility](COMPATIBILITY.md) and [release notes](CHANGELOG.md). The source is available under the [MIT license](LICENSE). PV*SOL is a trademark of Valentin Software GmbH. This independent project is unaffiliated with Valentin Software. No vendor software, project examples, libraries or design assets are redistributed.
