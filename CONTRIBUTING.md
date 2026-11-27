# Contributing

Thanks for helping. This project is a skill (Markdown instructions) plus a standard-library Python journal and a small Node installer.

## Setup
```bash
git clone https://github.com/DhruvHarani1/agent-software-company-subagents
cd agent-software-company-subagents
npm test          # Node installer tests + Python journal tests
```
Python 3.10+ and Node 16+ are the only requirements. There are no dependencies to install.

## Guidelines
- Keep the journal dependency-free and side-effect-free: it records, it never launches workers or contacts the network.
- Do not weaken the safety rules in `references/safety-protocol.md`. Roles and reviews grant no authority.
- Add or update a test for any behaviour change. Bump `VERSION` and `package.json` together (a test checks they match) and add a CHANGELOG line.
- Host adapter fixes (tool names for new agents) are very welcome in `references/host-adapters.md`.
- Report security issues privately through GitHub's "Report a vulnerability" button.

## Releasing (maintainers)
Tag `vX.Y.Z` matching `VERSION`; the release workflow tests and publishes to npm using the `NPM_TOKEN` repository secret.
