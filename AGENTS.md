# House rules for whoever builds, a person or a model

1. Work on the story's branch, `story/ISSUE`. Its map is in `.bdd/maps/`, its scenarios in `features/`, its promises in `core/Shop/Contracts.lean`.
2. `make check` runs everything a change has to pass. Run it until it's green, then push.
3. Decisions go in `core/Shop/Core.lean`, as part of `step`. The shell carries things in and out and never decides.
4. Every change to the core needs its proofs in `core/Shop/Proofs.lean`. If a proof won't go through, suspect the rule or the code before the proof: it's often a case nobody thought of. Say so on the issue.
5. You can't change what judges you: scenarios, contracts, checks, workflows, and tests that exist. You can add tests.
6. Personal text lives in `Details` and nowhere else. No free text in log lines, errors or exceptions.
7. Commits on trunk are small, and trunk is never red.

What to read first: `core/Boundary.lean` (the template), `core/Shop/Contracts.lean` (what is promised), `architecture.toml` (who may do what).
