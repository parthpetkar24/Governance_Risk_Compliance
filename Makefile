.PHONY: dev test build-questions sample-pdfs

dev:
	python run.py

test:
	pytest backend/tests

build-questions:
	python scripts/build_questions.py
	python scripts/coverage_report.py

sample-pdfs:
	python scripts/generate_sample_pdfs.py
