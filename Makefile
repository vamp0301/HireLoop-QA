PY ?= .venv/bin/python

# Load optional settings from .env (see .env.example); empty values are dropped
# so they don't override the defaults in code.
-include .env
export $(shell [ -f .env ] && grep -E '^[A-Z_]+=.+' .env | cut -d= -f1)

.PHONY: install run seed admin test smoke unit api ui faults newman testgen clean

install:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements.txt
	$(PY) -m playwright install chromium

run:            ## start HireLoop on http://127.0.0.1:8000
	$(PY) -m uvicorn app.main:app --reload

seed:           ## add fictional sample users, jobs and applications
	$(PY) -m app.cli seed

admin:          ## create an admin account: make admin EMAIL=you@example.com NAME="Your Name"
	$(PY) -m app.cli create-admin "$(EMAIL)" "$(NAME)"

test:           ## full suite in parallel with an HTML report
	$(PY) -m pytest -n auto --html=reports/report.html --self-contained-html --junitxml=reports/junit.xml \
		--screenshot only-on-failure --tracing retain-on-failure --output reports/artifacts

smoke:
	$(PY) -m pytest -m smoke -n auto

unit:
	$(PY) -m pytest tests/unit

api:
	$(PY) -m pytest tests/api tests/db -n auto

ui:
	$(PY) -m pytest tests/ui --screenshot only-on-failure --tracing retain-on-failure --output reports/artifacts

faults:         ## re-inject known bugs and prove the suite catches each one
	$(PY) scripts/fault_check.py

newman:         ## run the Postman collection (needs `make run` in another terminal)
	npx -y newman run postman/HireLoop.postman_collection.json --env-var baseUrl=http://127.0.0.1:8000

testgen:        ## generate test cases from a requirement with Claude
	$(PY) -m ai.testgen docs/requirements/apply_to_job.md

clean:
	rm -rf reports .pytest_cache hireloop.db
