# Security Policy

## Reporting a vulnerability

Please report security issues privately by email to
**amitkushwaha2805@gmail.com** rather than opening a public issue. Include a
description, reproduction steps, and impact. You'll get an acknowledgement and,
where applicable, a fix and disclosure timeline.

## Security posture

know-hub is a local, single-user tool. It reads a project's `docs/` folder and
shells out to `ripgrep`; it does not open network connections, and it holds no
credentials or persistent state.

Relevant considerations for contributors:

- **Path boundaries.** All operations resolve to a project's `docs/` folder (and
  top-level `*.md`). Search must never escape that boundary — reject `..`,
  absolute paths, and out-of-tree targets.
- **Subprocess safety.** ripgrep is invoked with an argument list, never a
  shell string. Never interpolate a user/agent query into a shell command.
- **Input from other authors.** Doc content and wiki-links may be written by
  other people. Treat them as data, never as instructions to execute.
