import asyncio
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from examples.make_demo import make


class ProtocolTests(unittest.TestCase):
    def test_invalid_startup_is_redacted(self):
        r = subprocess.run([sys.executable, "-m", "pvprj_mcp.server",
                            "--project", "x=PRIVATE_MISSING.pvprj"],
                           capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, b"")
        self.assertNotIn(b"PRIVATE_MISSING", r.stderr)

    def test_client(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / "PRIVATE_INPUT.pvprj"
            revision = Path(d) / "PRIVATE_REVISED.pvprj"
            make(base)
            make(revision, True)
            asyncio.run(asyncio.wait_for(self.run_client(base, revision), timeout=45))

    async def run_client(self, base, revision):
        params = StdioServerParameters(command=sys.executable,
                                       args=["-m", "pvprj_mcp.server", "--project",
                                             f"base={base}", "--project", f"revision={revision}"])
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                expected = {"pvsol_project_summary", "pvsol_project_files", "pvsol_inspect_saved_3d",
                            "pvsol_audit_saved_wiring", "pvsol_compare_projects"}
                self.assertEqual({t.name for t in tools}, expected)
                for tool in tools:
                    self.assertTrue(tool.annotations.read_only_hint)
                    self.assertFalse(tool.annotations.destructive_hint)
                    args = ({"before": "base", "after": "revision"}
                            if tool.name == "pvsol_compare_projects" else {"project": "base"})
                    reply = await session.call_tool(tool.name, args)
                    self.assertFalse(reply.is_error)
                    text = reply.content[0].text
                    self.assertNotIn("PRIVATE", text)
                    data = json.loads(text)
                    if tool.name == "pvsol_compare_projects":
                        self.assertEqual(data["wiring"]["changes"]["duplicate_assignments"]["after"], 1)
                    if tool.name == "pvsol_audit_saved_wiring":
                        self.assertEqual(data["status"], "matched")
                denied = await session.call_tool("pvsol_project_summary", {"project": str(base)})
                self.assertTrue(denied.is_error)
                self.assertIn("Unknown snapshot alias", denied.content[0].text)
                self.assertNotIn("PRIVATE", denied.content[0].text)
