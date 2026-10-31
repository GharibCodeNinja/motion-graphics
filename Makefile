# Common tasks. Run `make help`.
PY=.venv/bin/python -W ignore

help:
	@echo "make setup      create the virtual environment and install the Python packages"
	@echo "make doctor     check this machine and the libraries"
	@echo "make test       run every self-test (about 4 minutes)"
	@echo "make test-quick the fast subset"
	@echo "make test-treatments  every style's treatment on the sample video (about 15 minutes)"
	@echo "make test-motion       springs, push camera, HUD, carried transitions, icons, typing_ui, signature_visual, motion blur"
	@echo "make test-output       the output/<slug>/ folders: versions kept, media ignored by git"
	@echo "make test-sound        kick check, mono and encoded peak, licences, swaps, audition page, mix and sound report"
	@echo "make test-media        media components, cut-out tool, transitions and the HyperFrames lint"
	@echo "make test-brand        brand and wording from a page (a local fixture, no network)"
	@echo "make test-explainers   kinetic triplet, tilted card, charts, logo cloud, rotating word"
	@echo "make test-journey      the one-take hero journey"
	@echo "make test-broll        footage mode on a synthetic clip"
	@echo "make test-variety     six different briefs must come out as six different videos"
	@echo "make docs       regenerate the component reference"

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

doctor:
	$(PY) scripts/doctor.py

test:
	$(PY) scripts/selftest_flow.py
	$(PY) scripts/selftest_kit.py
	$(PY) scripts/selftest_treatments.py --quick
	$(PY) scripts/selftest_media.py
	$(PY) scripts/selftest_motion.py
	$(PY) scripts/selftest_direction.py
	$(PY) scripts/selftest_sound.py
	$(PY) scripts/selftest_output.py
	$(PY) scripts/selftest_brand.py
	$(PY) scripts/selftest_explainers.py
	$(PY) scripts/selftest_journey.py
	$(PY) scripts/selftest_broll.py
	$(PY) scripts/selftest_variety.py

test-direction:
	$(PY) scripts/selftest_direction.py

test-brand:
	$(PY) scripts/selftest_brand.py

test-explainers:
	$(PY) scripts/selftest_explainers.py

test-journey:
	$(PY) scripts/selftest_journey.py

test-broll:
	$(PY) scripts/selftest_broll.py

test-motion:
	$(PY) scripts/selftest_motion.py

test-output:
	$(PY) scripts/selftest_output.py

test-sound:
	$(PY) scripts/selftest_sound.py

test-media:
	$(PY) scripts/selftest_media.py

test-treatments:
	$(PY) scripts/selftest_treatments.py

test-variety:
	$(PY) scripts/selftest_variety.py

test-quick:
	$(PY) scripts/selftest_qa.py
	$(PY) scripts/selftest_audio.py
	$(PY) scripts/selftest_kit.py --quick

docs:
	$(PY) scripts/kit_build.py --docs
