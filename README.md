<p align="center"><img src="assets/social-preview.png" alt="session-namer: Give every unnamed Claude Code session a readable name for /resume." width="100%"></p>

# session-namer

**Give every unnamed Claude Code session a readable name for /resume.**

Claude Code titles an unnamed session from its first prompt, which is rarely what the whole session turned out to be about. This script reads the transcripts in `~/.claude/projects`, asks Sonnet to name each one in 4 to 8 words ("Fixed login redirect in billing app"), and can write that name back so `/resume` shows it.

## Install

One file, Python 3.8+, no packages. You need the `claude` command on your PATH.

```bash
curl -O https://raw.githubusercontent.com/ai-suntzu/session-namer/main/session_namer.py
```

or copy `session_namer.py` from this repo.

## Use

```bash
python session_namer.py               # dry run: prints proposed names, changes no files (still one model call per session)
python session_namer.py --limit 5     # only five sessions
python session_namer.py --write       # add the names to the transcripts
```

Example dry-run output:

```
23 unnamed idle sessions; naming 10
3f9a1c0e Fixed login redirect loop in billing-app
a81b77d2 Planned database migration for orders table
```

## What it will and will not touch

- Skips any session that already has a name, was modified in the last 60 minutes (it may be live), or has fewer than 3 real prompts.
- `--write` inserts one `custom-title` line at the top of the transcript file and restores the file's modified time. It edits a file Claude Code owns, so copy `~/.claude/projects` first if the history matters to you. To undo a name, delete the first line of that `.jsonl` file.
- Each name costs one Sonnet call (set `MODEL` at the top of the script to change it). The transcript summary (prompts, file names, last replies) is sent to the model through your own `claude` login. It does not call any other service.

## Why Sun Tzu?

> "The control of a large force is the same principle as the control of a few men: it is merely a question of dividing up their numbers."
> Sun Tzu, *The Art of War*, ch. V, "Energy" (Lionel Giles translation, 1910)

A hundred sessions are unmanageable until each one has a label. Naming is the dividing up.

## Topics

`claude-code`, `session-management`, `python`, `developer-tools`, `productivity`, `ai-agents`, `cli`, `sun-tzu`

## More from AI Suntzu

- [open-firecrawl](https://github.com/ai-suntzu/open-firecrawl): a self-hosted web scraper and search server, built so agents stop burning API credits.
- [agentic-crew](https://github.com/ai-suntzu/agentic-crew): the LLM Council with hands, tools and work zones: plan, build and review as separate steps.

## License

MIT. See [LICENSE](LICENSE).
