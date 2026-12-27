# safe-test-run

An AI wrote the tests. You run them, and they get your API keys, your network and all your files. This runs them with an empty home, no keys and no network.

## The problem

`python3 -m unittest` runs whatever is in the test files, with everything that you have. Your shell carries tokens in its environment. A test that was written in ten seconds can call a paid API, send an e-mail, or clean up the wrong folder. It does not have to be evil. Careless is enough.

## See what a test can do

`nosy.py` is a made-up "test". It harms nothing: it looks what it could do, and tells. This is the output on Linux; macOS names the error `PermissionError`.

```
$ python3 nosy.py
What this command can do here:
  read DEMO_API_KEY from the environment       POSSIBLE
  write into the project folder                POSSIBLE
  write into the home folder                   POSSIBLE
  send something to another computer           POSSIBLE

$ python3 saferun.py -- python3 nosy.py
What this command can do here:
  read DEMO_API_KEY from the environment       held back (it is not there)
  write into the project folder                held back (OSError)
  write into the home folder                   POSSIBLE (an empty one)
  send something to another computer           held back (OSError)
saferun: exit code 0
  taken away: 5 variables of your shell, among them 2 with a name like a secret
  network: only inside this computer
  writing: only in the two empty folders
  files that it left there, deleted now: none
```

## Use it

```
python3 saferun.py -- python3 -m unittest
python3 saferun.py -- npm test
python3 saferun.py --keep DATABASE_URL -- make test      # let one variable through, by name
```

| What the command gets | How |
|---|---|
| an environment with `PATH` and little more | a new environment, on every system |
| an empty home folder and an empty folder for temporary files | two new folders, deleted at the end |
| no network but the one inside this computer | `sandbox-exec` on macOS, `bwrap` (bubblewrap) on Linux |
| the right to write only in these two folders | the same |

Without `sandbox-exec` or `bwrap` it starts **nothing** and says so. `--keys-only` runs the command with a clean environment alone, and says what is open.

One trap that I fell into: do not give the home folder and the temporary folder the same place. Tests leave files behind, and the next check of the home folder finds them.

## Files

| File | What it is |
|---|---|
| `saferun.py` | The tool, one file |
| `nosy.py` | The curious "test" |
| `test_saferun.py` | Tests. Those of the sandbox are skipped where there is none |

Python 3.9 or newer, no other packages. Exit code: that of your command, or 2 when it was not started. Tests: `python3 -m unittest`

## Limits

- **This is a seat belt and no prison.** The command can still read most files of your computer. It cannot send them away through the network, but it can print them.
- For daily work with an agent use the sandbox of your agent, a container, or a tool that is made for it, such as Anthropic's open-source [sandbox-runtime](https://github.com/anthropics/sandbox-runtime). This one is small enough to read before you trust it.
- `sandbox-exec` is on every Mac, but Apple gives no promise for its future.
- Tests that need the internet, write into the project folder or talk through a Unix socket fail in it. That is the purpose, and sometimes a nuisance.

## Who wrote it

Thomas Lee, United Kingdom, with the help of AI tools. I build software with AI coding agents and write down what goes wrong on the way. Videos: YouTube, [@tomforce](https://www.youtube.com/@tomforce). More small tools from the same work: [github.com/tforcepower](https://github.com/tforcepower?tab=repositories).

MIT licence.
