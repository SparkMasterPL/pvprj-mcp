# Compatibility notes

The parser targets saved archives observed with PV*SOL premium 2023. It reads a subset of Project.xml and, when present, the geometry and wiring XML inside Visu3D. Missing optional sections are allowed. A present but unsupported section can fail loading. New versions require independent testing.

## Local checks for 0.1.0rc1

- Windows, Python 3.12, MCP Python SDK 2.3.0.
- 25 distinct example archives from a local 2023 installation produced summary reports. Twelve contained both recognized geometry and wiring reports. This measures parsing coverage only.
- An independently saved engineering project was checked locally for consistency of the field total, placements and unique assignments. The source file and its contents remain private.
- Only generated fixtures are used by the public test suite. The example archives and any vendor data are absent from this repository.

## What to verify manually

For a project you may use, compare the field total, recognized placements and string lengths with the saved design shown by the application. Check the inverter and tracker order before interpreting a row. A recognized layout can still be incomplete, and changes preserving all reported aggregates can go unnoticed. Report the product version and a synthetic reproduction if a new schema requires support.
