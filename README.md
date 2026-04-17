# Snitch

> A snitch for Claude Code. Sits in the next terminal and tells you what it's doing.

_Screen recording coming. Drop `docs/demo.gif` into the repo and replace this line with_ `![Snitch](docs/demo.gif)`.

When Claude Code is running, two things get lost: what it's actually doing right now (the CLI scrolls past too fast), and the markdown files it writes (reports, emails, notes that you want to clean up before sending). Snitch is the second screen that fixes both.

## What it does

Two screens. Switch with `m` (Monitor) and `d` (Docs), quit with `q`.

- **Monitor**: live feed of Claude's activity in your project. Tool calls, file edits, what got touched.
- **Docs**: the markdown files Claude writes, in a sidebar with an editor. Edit on the fly, copy to clipboard with a keystroke.

A PostToolUse hook auto-captures any `.md` file Claude writes, so Docs always has the latest.

## Install

```bash
git clone https://github.com/Rich478/snitch.git
cd snitch
pip install -e .
snitch --install-hooks
```

That last command registers the hook in `~/.claude/settings.json` so Claude tells Snitch about every markdown file it writes.

## Use it

```bash
snitch                       # monitor mode in current directory
snitch monitor ~/some/dir    # monitor a specific project
snitch docs                  # documents mode
snitch docs report.md        # open a specific markdown file
```

Other commands:

```bash
snitch --status              # is it running?
snitch --stop                # stop the running instance
snitch --auto-start          # launch alongside each Claude Code session
```

## Why

**Docs.** A lot of my Claude sessions end with output that matters (a report, an email, a session summary) that needs a quick edit before going to a colleague. Going back through the CLI to find, copy, and clean it up was the slow part.

**Monitor.** The other half is keeping an eye on project bloat. Claude creates new scripts, plans, and helper files as it works, and those pile up fast in the codebase and in the context window. Seeing it happen live in the next terminal means I can catch it and push back without having to be in an IDE.

## Built with

Python, Textual, watchdog, pyperclip.

## License

MIT. See [LICENSE](LICENSE).
