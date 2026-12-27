#!/usr/bin/env python3
"""saferun.py - run tests that an AI wrote, without giving them your keys, your network or your files.

    python3 saferun.py -- python3 -m unittest            run it in this folder, print what was held back

What the command gets:
  * an empty home folder and an empty folder for temporary files, two different ones
  * an environment with PATH and little more: no API key, no token, no password that your shell carries
  * no network but the one inside this computer
  * the right to write in these two folders only; your project can be read and not changed

macOS: the last two points are done by sandbox-exec, Linux: by bwrap (bubblewrap). Where they are not installed the program
stops, unless you say --keys-only, and then it protects your keys and nothing else, and says so.

THIS IS A SEAT BELT AND NO PRISON. The command can still read most files of your computer. For more use a container, a virtual
machine or a tool that is made for it. Exit code: that of your command, or 2 when it was not started.
Python 3.9 or newer, no other packages."""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

KEEP = ("PATH", "LANG", "LC_ALL", "TERM")
SECRET = re.compile(r"key|token|secret|passw|credential|auth|cookie|session", re.I)
PROFILE = """(version 1)
(allow default)
(deny network-outbound)
(deny network-inbound)
(deny network-bind)
(allow network-outbound (remote ip "localhost:*"))
(allow network-inbound (local ip "localhost:*"))
(allow network-bind (local ip "localhost:*"))
(deny file-write*)
(allow file-write* (subpath "{home}") (subpath "{temp}") (literal "/dev/null") (literal "/dev/tty") (subpath "/dev/fd"))
"""


def tool():
    """The program that holds the command back, or None."""
    if sys.platform == "darwin":
        return shutil.which("sandbox-exec")
    return shutil.which("bwrap")


def environment(home, temp, keep=()):
    clean = {k: os.environ[k] for k in (*KEEP, *keep) if k in os.environ}
    clean.update(HOME=home, TMPDIR=temp, PYTHONDONTWRITEBYTECODE="1")
    return clean


def command_line(words, home, temp, how):
    if how is None:
        return list(words)
    if how.endswith("sandbox-exec"):
        return [how, "-p", PROFILE.format(home=home, temp=temp), *words]
    return [how, "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--bind", home, home, "--bind", temp, temp,
            "--unshare-net", "--die-with-parent", "--chdir", os.getcwd(), *words]


def run(words, keys_only=False, keep=()):
    """(exit code or None, words for the user)"""
    how = None if keys_only else tool()
    if how is None and not keys_only:
        name = "sandbox-exec" if sys.platform == "darwin" else "bwrap (package bubblewrap)"
        return None, f"saferun: {name} is not here, so nothing was started. --keys-only runs it with your keys taken away and no more"
    with tempfile.TemporaryDirectory(prefix="saferun-") as place:
        place = os.path.realpath(place)                     # on macOS /tmp and /var are links, and the sandbox wants the real place
        home, temp = os.path.join(place, "home"), os.path.join(place, "temp")
        os.mkdir(home)
        os.mkdir(temp)
        clean = environment(home, temp, keep)
        done = subprocess.run(command_line(words, home, temp, how), env=clean)
        left = sorted(os.path.relpath(os.path.join(d, f), place) for d, _, names in os.walk(place) for f in names)
    held = sorted(k for k in os.environ if k not in clean)
    secret = [k for k in held if SECRET.search(k)]
    told = [f"saferun: exit code {done.returncode}",
            f"  taken away: {len(held)} variables of your shell" + (f", among them {len(secret)} with a name like a secret" if secret else ""),
            "  network: only inside this computer" if how else "  network: OPEN (--keys-only)",
            "  writing: only in the two empty folders" if how else "  writing: OPEN (--keys-only)",
            f"  files that it left there, deleted now: {', '.join(left) if left else 'none'}"]
    return done.returncode, "\n".join(told)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run a command without your keys, your network and your files.")
    parser.add_argument("--keys-only", action="store_true", help="run it without a sandbox; only the environment is clean")
    parser.add_argument("--keep", action="append", default=[], metavar="NAME", help="let one variable of your shell through")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- and then the command")
    a = parser.parse_args(argv)
    words = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not words:
        parser.error("give a command after --")
    code, told = run(words, a.keys_only, a.keep)
    sys.stdout.flush()
    print(told, file=sys.stderr)
    return 2 if code is None else code


if __name__ == "__main__":
    sys.exit(main())
