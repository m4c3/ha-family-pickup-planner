# Development and quality checks

Work on develop. Keep main on the tested release commit. Never rewrite published tags.

## Local checks

Use Python 3.13 and Node.js 22 from the repository root:

```sh
python -m pip install ruff==0.11.13 coverage==7.8.2
ruff check --select F custom_components tests tools
python -m compileall -q custom_components tests
coverage run -m unittest discover -s tests -v
coverage report -m
npm exec --yes --package=eslint@9.28.0 -- eslint custom_components/family_pickup_planner/frontend/pickup-planner-card.js
node tests/test_frontend_translations.cjs
```

The Tests workflow also runs the frontend behavior regressions and synthetic planner benchmark. The HA runtime workflow runs the runtime suites using real HA packages with controlled dependencies on 2026.3.0 and stable. It combines branch and statement coverage with the unit measurements using relative source paths. Download the combined-python-coverage artifact to inspect HTML and XML. The initial measured combined coverage was approximately 68%; the enforced floor is 67%, allowing for rounding and small source changes. Raise the floor as additional tests improve the baseline. Do not equate this metric with full end-to-end testing.

See [performance](performance.md) and [acceptance tests](test-plan.md). HA Store restore tests exercise serialized settings and plan snapshots, not full system backup archives. Live Companion App delivery, calendar providers, concurrent interactive clients and full HA backup restore still require acceptance testing.

## Dependencies and releases

Dependabot proposes grouped weekly GitHub Actions updates to develop; review all changes and CI results before merging. Tool versions embedded in workflow shell commands are not currently managed by Dependabot.

Update manifest and CHANGELOG for each release. The publish workflow extracts the version-specific changelog and verifies successful Tests, HACS/Hassfest and both HA runtime jobs plus combined coverage on the exact candidate SHA before creating the release and fast-forwarding main. Never move a published tag.
