# Security and privacy

The current release candidate accepts trusted saved project files chosen by the local operator. Do not expose this command as a network service or use it to inspect anonymous uploads. File size and XML structure limits reduce resource use but are not a sandbox. Parsing ZIP directory metadata occurs before the member count check.

Use read-only local copies in a directory under your control. Device aliases and network paths must not be used. The file itself cannot be a symbolic link. Do not configure files in directories writable by untrusted users. The operator controls the command line, parent directories and interpreter. Use a current patched Python 3.12 runtime.

Only aggregate reports and numeric field strings are exposed by the tools. Reports and local logs can still be sensitive. Never publish project archives, raw XML, MCP transcripts, paths or private keys.

Report suspected issues privately through GitHub's **Report a vulnerability** option when enabled. If unavailable, open a public issue requesting a private channel without technical details or customer data. Include version and affected tool privately. Maintainers should reproduce with synthetic input and review a regression test before publishing a fix.
