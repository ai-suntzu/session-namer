"""Name unnamed Claude Code sessions so /resume is readable.

  python session_namer.py                dry run: print proposed names, change nothing
  python session_namer.py --write        also add the name to each transcript (see README)
  python session_namer.py --limit 5      name at most 5 sessions (default 10)
  python session_namer.py --ids a1b2c3d4 only sessions whose id starts with these 8 characters

Never touches a session that already has a name, was modified in the last 60 minutes
(it may be live), or has fewer than 3 real prompts.
"""
import argparse, glob, json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
import time

PROJECTS = os.path.join(os.path.expanduser("~"), ".claude", "projects")
MODEL = "sonnet"
IDLE_SECS = 3600
NOISE = re.compile(r"^(\[Request interrupted|/compact|/clear|/resume|/cd)", re.I)

NAME_PROMPT = (
    "Below is a summary of a whole Claude Code work session. Name it in 4-8 words (HARD LIMIT 8): the MAIN "
    "purpose or output across the whole session, not just its last phase. If it had two distinct phases, cover both. "
    "Start with a verb like Built, Fixed, Decided, Planned, Diagnosed. Include the project name (from the launch "
    "folder or prompts) when there is one. Plain hyphens only, no quotes, no trailing period. "
    "Reply with the name only.\n\n{extract}")


def ask(prompt):
    # own system prompt and no tools/MCP: otherwise each call drags the full tool list along
    p = subprocess.run(
        ["claude", "-p", "--model", MODEL, "--no-session-persistence", "--setting-sources", "",
         "--disable-slash-commands", "--tools", "", "--strict-mcp-config",
         "--system-prompt", "You name Claude Code work sessions."],
        input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=180,
        shell=(os.name == "nt"), cwd=os.environ.get("TEMP", "."))
    out = re.sub(r"\s+", " ", p.stdout).strip().strip('"')
    if p.returncode or not out:
        raise RuntimeError("claude -p failed: " + (out or p.stderr)[:200])
    return out


def text_of(msg):
    c = msg.get("content")
    if isinstance(c, list):
        c = " ".join(b.get("text", "") for b in c if b.get("type") == "text")
    return c.strip() if isinstance(c, str) else ""


def load(path):
    """-> events: ('prompt', text) | ('reply', text) | ('file', basename), plus the launch folder."""
    ev, cwd = [], ""
    for line in open(path, encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        cwd = cwd or r.get("cwd", "")
        m = r.get("message") if isinstance(r.get("message"), dict) else {}
        if r.get("type") == "user" and not r.get("isMeta"):
            t = text_of(m)
            if t and not t.startswith("<") and not NOISE.search(t):
                ev.append(("prompt", re.sub(r"\s+", " ", t)))
        elif r.get("type") == "assistant":
            for b in m.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip():
                    ev.append(("reply", re.sub(r"\s+", " ", b["text"])))
                elif isinstance(b, dict) and b.get("type") == "tool_use":
                    fp = (b.get("input") or {}).get("file_path")
                    if fp and b.get("name") in ("Write", "Edit"):
                        ev.append(("file", os.path.basename(fp)))
    return ev, cwd


def extract(ev, cwd):
    """All prompts (first 12 + last 8 if more than 20), files touched, last 3 replies."""
    prompts = [t for k, t in ev if k == "prompt"]
    shown = prompts if len(prompts) <= 20 else prompts[:12] + ["[...]"] + prompts[-8:]
    files = list(dict.fromkeys(t for k, t in ev if k == "file"))[:12]
    replies = [t for k, t in ev if k == "reply"][-3:]
    lines = ["Launch folder: " + os.path.basename(cwd.rstrip("/\\")), "Prompts (user):"] + ["- " + p[:250] for p in shown]
    lines += ["Files written/edited: " + (", ".join(files) or "none"), "Last assistant messages:"] + ["- " + r[:400] for r in replies]
    return "\n".join(lines)


def name_it(ex):
    p = NAME_PROMPT.format(extract=ex)
    for _ in range(3):
        n = ask(p)
        if len(n.split()) <= 8:
            return n
        p += "\n\nYour last answer was too long. Max 8 words."
    return None


def has_title(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return any('"custom-title"' in line for line in f)


def prepend_title(path, sid, name):
    rec = json.dumps({"type": "custom-title", "customTitle": name, "sessionId": sid}, ensure_ascii=False) + "\n"
    st = os.stat(path)
    data = open(path, "rb").read()
    tmp = path + ".tmp"
    open(tmp, "wb").write(rec.encode("utf-8") + data)
    os.replace(tmp, path)
    os.utime(path, (st.st_atime, st.st_mtime))  # keep the modified time so /resume order does not change


def candidates(ids):
    out = []
    for path in glob.glob(os.path.join(PROJECTS, "*", "*.jsonl")):
        sid = os.path.basename(path)[:-6]
        if ids and sid[:8] not in ids:
            continue
        if time.time() - os.path.getmtime(path) < IDLE_SECS or has_title(path):
            continue
        ev, cwd = load(path)
        if sum(1 for k, _ in ev if k == "prompt") >= 3:
            out.append((sid, path, extract(ev, cwd)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--ids", nargs="*")
    a = ap.parse_args()
    todo = candidates(set(a.ids or []))
    print("%d unnamed idle sessions; naming %d" % (len(todo), min(len(todo), a.limit)), flush=True)
    todo = todo[: a.limit]

    def one(c):
        try:
            return c[0], c[1], name_it(c[2])
        except Exception as e:
            print(c[0][:8], "[error]", e, flush=True)
            return c[0], c[1], None

    with ThreadPoolExecutor(4) as pool:
        for sid, path, name in pool.map(one, todo):
            print(sid[:8], name or "[no usable name]", flush=True)
            if a.write and name:
                prepend_title(path, sid, name)


if __name__ == "__main__":
    main()
