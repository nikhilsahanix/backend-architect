# Contributing to Backend Architect

Thanks for helping improve this skill. It's a set of Markdown instructions plus one Python
script, so contributing is approachable even if you've never shipped a "real" package.

## Ways to contribute

- **Fix or sharpen guidance** in `SKILL.md` or any `references/*.md`.
- **Add a framework** (e.g. Ruby/Rails, .NET, Elixir/Phoenix) as a new
  `references/scaffolding-<framework>.md` plus a branch in `SKILL.md` Phase 3.
- **Tune the decision matrix** — thresholds in `references/decision-matrix.md` and the
  matching scores/weights in `scripts/score_architecture.py`.
- **Update security defaults** as standards evolve (new OWASP releases, NIST guidance).
- **Improve the templates** in `assets/templates/`.

## Ground rules

1. **Keep it grounded.** Architecture and security claims should trace to a credible source
   (a standard, a survey, a widely-cited practitioner). Note the source in the PR.
2. **Stay framework-honest.** Pin versions in the compatibility matrices and verify the
   APIs you reference actually exist in those versions.
3. **Don't weaken the security baseline** without a clear, documented reason. Defaults are
   deny-by-default for a reason.
4. **Respect progressive disclosure.** Keep `SKILL.md` focused (ideally under ~500 lines);
   push depth into `references/`. If a reference exceeds ~300 lines, give it a table of
   contents.
5. **The script must stay dependency-free** (Python standard library only) and keep its
   `--json` output stable.

## Making a change

```bash
# 1. Fork and clone
git clone https://github.com/<your-fork>/backend-architect.git
cd backend-architect

# 2. Sanity-check the scorer still runs and behaves
python scripts/score_architecture.py --team-size 6 --peak-rps 200 --avg-rps 20 \
  --latency-p95-ms 200 --domain-count 2 --compliance none --ops-maturity basic \
  --data-consistency strong --budget lean
# small team should land in "Modular Monolith"

python scripts/score_architecture.py --team-size 80 --peak-rps 60000 --avg-rps 5000 \
  --latency-p95-ms 600 --domain-count 7 --tech-heterogeneity mixed --compliance multi \
  --ops-maturity mesh --data-consistency eventual --deploy-pressure high --budget generous
# large org should land in selective/full microservices
```

## Testing your changes to the skill itself

The most realistic test is to install the skill locally and run a few prompts through your
agent (see the `skill-creator` skill if you want a structured eval loop). At minimum,
confirm:

- The skill triggers on intent prompts ("help me set up a backend", "monolith vs
  microservices").
- The interview asks for the right inputs and doesn't over-interrogate.
- The recommended architecture matches the inputs and the ADR is filled out.
- Scaffolded code respects the import rules and passes the validation gate.

## Pull requests

- Keep PRs focused (one framework, one matrix change, one doc cleanup).
- Update `CHANGELOG.md` under an "Unreleased" heading.
- Bump the `version` in `SKILL.md` frontmatter for user-visible behavior changes
  (semver: patch = fixes, minor = additive, major = breaking guidance changes).

## Code of conduct

Be kind and constructive. Assume good faith. This is a shared resource for people building
real systems.
