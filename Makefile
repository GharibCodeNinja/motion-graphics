# Common tasks. Run `make help`.
PY=.venv/bin/python -W ignore

help:
	@echo "make setup      create the virtual environment and install the Python packages"
	@echo "make doctor     check this machine and the libraries"
	@echo "make test       run every self-test (about 4 minutes)"
	@echo "make test-quick the fast subset"
	@echo "make docs       regenerate the component reference"

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

doctor:
	$(PY) scripts/doctor.py

test:
	$(PY) scripts/selftest_flow.py
	$(PY) scripts/selftest_kit.py

test-quick:
	$(PY) scripts/selftest_qa.py
	$(PY) scripts/selftest_audio.py
	$(PY) scripts/selftest_kit.py --quick

docs:
	$(PY) scripts/kit_build.py --docs
