# Contributing

[Documentation](docs/README.md) · [Architecture](ARCHITECTURE.md)

## Development

With Git and [uv](https://docs.astral.sh/uv/) installed:

```bash
git clone https://github.com/e-south/motif-balance.git
cd motif-balance
# Install the locked development tools and library dependencies.
uv sync --locked --group dev
# Prepare the environment and check the repository contracts.
bash ./scripts/preflight --strict
# Run tests, documentation checks and package-installation checks.
bash ./scripts/verify
```

Run relevant tests while editing and the full verification command before submitting.
Add a regression test for behavior changes. Preserve the [scoring and selection
contracts](DESIGN.md); describe compatibility changes to scores or schemas explicitly.

Source file, test, and script headers include the package name, repository-relative
path, brief purpose, and author attribution. In shell scripts, use comment lines below the shebang.

## Pull requests

Explain the problem, what changed and how you checked it. Update examples or
command documentation when needed. Keep numerical changes separate from refactors.
Public motif examples need source identifiers and redistribution terms.

See the [security policy](SECURITY.md) for sensitive reports and the
[release procedure](docs/reference/prerelease.md) for distribution builds.
