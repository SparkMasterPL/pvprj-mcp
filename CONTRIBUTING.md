# Contributing

Start with the README setup. Please make one change per pull request.

1. Reproduce the issue using an invented XML fragment or the example generator.
2. Add a test with an expected result based on the fragment. Preserve missing-versus-zero behavior.
3. Run `python -m pip install .` again after changes and `python -m unittest discover -s tests -v` in the same environment. The protocol tests start a child process.
4. Describe supported schemas and changes to counts. Include OS and Python version, expected and actual numerical output.

Never attach original .pvprj files, weather data, consumption profiles, screenshots or customer metadata. The repository deliberately tracks a narrow set of paths. Extend the allowlist only for reviewed source files. Do not use forced adds for private material.

Maintainers should review protocol permissions, redact errors, compare output before and after the change, and run tests against the distribution from a clean checkout before tagging. Contributions must be yours to publish under the repository license. See SECURITY.md for reporting guidance.
