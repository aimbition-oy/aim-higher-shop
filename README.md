# aim-higher-shop

A small web shop with real rules about customer data, built to show one thing: **formal proofs that shape the architecture**, instead of checking it afterwards.

It's a demo. No real customers, no real payments.

## How it's built

```mermaid
flowchart LR
  U["Customer or warehouse"] -->|HTTP| S["shell/<br/>carries things in and out"]
  S -->|"world + request"| C["core/<br/>makes every decision, proved"]
  C -->|"new world + answer + log lines"| S
  S --> D[("people")]
  S --> O[("orders")]
  S --> L["log"]
```

**The core** (`core/`, Lean 4) is one pure function: the world and a request go in, the new world, an answer and log lines come out. It's the code that runs, not a model of it.

**The shell** (`shell/`, Python's standard library only) speaks HTTP, stores the world and prints the log. It decides nothing, and `architecture.toml` lists what each file may do.

## The template

`core/Boundary.lean` says what a module is. It comes with a short **policy** that people read and approve:

- what is true at all times,
- what counts as personal,
- **who may learn something about whom.** Everything else is forbidden.

And it has to bring five proofs. Without them it doesn't compile:

| Proof | In plain words |
|---|---|
| `sound_start`, `sound_step` | What has to be true stays true, whatever is asked |
| `contained` | Personal data never seeps into the rest of the system |
| `secret` | Whoever the policy doesn't name learns nothing |
| `silent` | The log tells nothing personal |

What follows for the whole life of the system, for any number of requests in any order, is proved once, for every module.

A new module starts from these files: `Words.lean` (its types), `Contracts.lean` (policy and promises, approved by people), `Core.lean` (the code), `Proofs.lean`.

## Build it

You need Lean 4.24 (`deploy/install-lean.sh`) and Python 3.12 or newer.

```sh
pip install --require-hashes -r requirements.txt
make check              # boundaries, governance, proofs, unit tests, API tests
make test-environment   # deploys a release over the data of the version before, and tests it there
make bugs               # plants bugs in the core and sees who notices
```

## How a change gets on trunk

1. A story is an **issue**. Its examples, scenarios and contracts are agreed there.
2. People approve the exact text with a comment on the issue.
3. The code is written on the story's branch until `make check` is green.
4. A short-lived pull request goes into the **merge queue**. There the newest trunk, the stories ahead and this one are built together, deployed to the test environment and tested.
5. Only then does it land on trunk.

`governance/eu.toml` connects EU law to rules, scenarios and proofs. It's an engineering map, not legal advice.

## What isn't proved

- That Lean's compiler turns the proved function into the right machine code.
- The few lines in `core/Main.lean` that read and write JSON.
- The shell. It's small, checked against `architecture.toml` and tested from outside, including a search for personal data in every file it leaves behind.
- Backups, and what the disk itself keeps after something was overwritten.
- Speed: every request hands the core the whole world. Fine for a demo, not for a big shop.
