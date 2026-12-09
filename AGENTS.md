# AGENTS.md

<!-- ai-team:begin -->
## AI engineering team (ai-team)

This section is a map. Details live in `.ai-team/`:

| Topic | File |
|---|---|
| architecture | `.ai-team/architecture.md` |
| business rules | `.ai-team/business_rules.md` |
| frontend guidelines | `.ai-team/frontend_guidelines.md` |
| backend guidelines | `.ai-team/backend_guidelines.md` |
| database schema | `.ai-team/database_schema.md` |
| development environment | `.ai-team/development_environment.md` |
| security guidelines | `.ai-team/security_guidelines.md` |
| testing guidelines | `.ai-team/testing_guidelines.md` |
| testing strategy | `.ai-team/testing_strategy.md` |
| test environment | `.ai-team/test_environment.md` |
| baseline test report | `.ai-team/baseline_test_report.md` |
| enforced configuration | `.ai-team/config.yaml` |

Rules enforced by the ai-team application (not by this file):
- Independent QA tests live in `backend/tests/qa`, `frontend/src/qa`; only the QA agent may change them.
- Agents never merge, deploy, or publish; humans review every pull request.
- `.ai-team/`, `AGENTS.md`, `CLAUDE.md` and CI configuration are protected from agent edits.
<!-- ai-team:end -->
