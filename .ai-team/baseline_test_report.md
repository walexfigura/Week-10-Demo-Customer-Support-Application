# Baseline test report

> Proposed by `ai-team onboard` on 2026-12-09 (provider: claude). Review and correct before relying on it. Unknown or inapplicable information is marked explicitly.

## Baseline results

| Check | Command | Status | Exit | Detail |
|---|---|---|---|---|
| backend-ruff | `cd backend && .venv/bin/python -m ruff check .` | passed | 0 | exit code 0 |
| backend-ruff-format | `cd backend && .venv/bin/python -m ruff format --check .` | passed | 0 | exit code 0 |
| backend-pytest | `cd backend && .venv/bin/python -m pytest -q` | passed | 0 | exit code 0 |
| backend-security-subset | `cd backend && .venv/bin/python -m pytest -q tests/test_cross_organization.py tests/test_unauthorized_access.py tests/test_authorization.py tests/test_auth.py` | passed | 0 | exit code 0 |
| frontend-lint | `cd frontend && npm run lint` | passed | 0 | exit code 0 |
| frontend-typecheck | `cd frontend && npm run typecheck` | passed | 0 | exit code 0 |
| frontend-test | `cd frontend && npm run test` | passed | 0 | exit code 0 |
| frontend-build | `cd frontend && npm run build` | passed | 0 | exit code 0 |
| frontend-e2e | `cd frontend && npx playwright test` | execution_error | 1 | exit code 1; environment gap: Executable doesn't exist at /tmp/home/.cache/ms-playwright |
| verify-script | `bash scripts/verify.sh` | execution_error | 1 | exit code 1; environment gap: Executable doesn't exist at /tmp/home/.cache/ms-playwright |
| backend-ruff-sast | `cd backend && .venv/bin/python -m ruff check .` | passed | 0 | exit code 0 |
| security-tests | `cd backend && .venv/bin/python -m pytest -q tests/security` | failed | 4 | exit code 4 |
| e2e-api-authorization | `cd frontend && npx playwright test e2e/api-authorization.spec.ts` | passed | 0 | exit code 0 |
| independent-tests | `mkdir -p "$PWD/.ai-team-results" && export PYTEST_ADDOPTS="${PYTEST_ADDOPTS:+$PYTEST_ADDOPTS }--junitxml=$PWD/.ai-team-results/independent-tests.xml" && { (cd backend && if [ -d tests/qa ]; then .venv/bin/python -m pytest -q tests/qa; else echo 'no backend QA tests'; fi) && (cd frontend && npx vitest run --passWithNoTests src/qa)
}` | execution_error | 0 | no JUnit report was produced; results cannot be confirmed |
| independent-security-tests | `mkdir -p "$PWD/.ai-team-results" && export PYTEST_ADDOPTS="${PYTEST_ADDOPTS:+$PYTEST_ADDOPTS }--junitxml=$PWD/.ai-team-results/independent-security-tests.xml" && { cd backend && .venv/bin/python -m pytest -q tests/security
}` | skipped | 4 | no tests were executed |

## Verification gaps

- Playwright E2E needs Chromium, which has to be downloaded at setup time. Without network access the E2E suite, scripts/verify.sh and `make test` / `make verify` cannot pass in the sandbox, so treat E2E as optional.
- There are no CI configuration files. The only reference for expected results is BASELINE_VERIFICATION.md (104 pytest, 28 vitest and 6 Playwright tests passing on macOS), and those numbers were not re-run in this onboarding.
- Docker Compose test profiles (backend-tests, frontend-tests) were never run, even in the baseline, because the Docker daemon was unavailable. Docker is not available in the sandbox either.
- backend/requirements-dev.txt pins unusual package names, httpx2==2.18.1 and httpcore2==2.18.1, instead of the usual httpx and httpcore that FastAPI's TestClient normally imports. If pip install or the TestClient import fails, this is the likely cause. Their provenance should also be checked as a possible supply-chain risk. I did not verify this.
- There is no coverage tooling (no pytest-cov or vitest coverage config), so coverage cannot be measured.
- backend/tests/qa needs an __init__.py so the package import works the same way as in backend/tests. If QA writes no backend tests the directory won't exist, which is why the independent command guards with an existence check.
- QA test files under frontend/src/qa are type-checked, linted and built along with the app, so a type error in a QA test would break the typecheck, lint and build gates.
- No CI configuration in the repository, so no security checks are enforced automatically.
- No SCA or dependency-audit tooling (no pip-audit or npm audit step), and the sandbox has no network, so vulnerability databases can't be checked.
- No secret scanning tool configured (gitleaks/trufflehog). Only .gitignore keeps .env out of git.
- backend/requirements-dev.txt pins 'httpx2==2.18.1' and 'httpcore2==2.18.1' instead of the well-known 'httpx'/'httpcore', which FastAPI's TestClient uses. Possible typosquat or supply-chain risk. A human should confirm where these packages come from. They are dev/test only.
- backend/tests/security/ does not exist yet and needs an __init__.py. Its tests will also run under the full pytest suite, because testpaths=['tests'].
- Known accepted limitations: no rate limiting or lockout on login, no MFA, no audit logging, tokens stored in sessionStorage (exposed to any XSS).
- environment gap: baseline check 'frontend-e2e' could not run in the configured execution environment (exit code 1; environment gap: Executable doesn't exist at /tmp/home/.cache/ms-playwright); this is not a test failure
- environment gap: baseline check 'verify-script' could not run in the configured execution environment (exit code 1; environment gap: Executable doesn't exist at /tmp/home/.cache/ms-playwright); this is not a test failure
- baseline check 'security-tests' fails before any change (pre-existing): exit code 4
- environment gap: baseline check 'independent-tests' could not run in the configured execution environment (no JUnit report was produced; results cannot be confirmed); this is not a test failure
- baseline check 'independent-security-tests' is skipped

## Discovery

- Languages: Python, TypeScript, JavaScript
- Test files: 22
- CI files: none
