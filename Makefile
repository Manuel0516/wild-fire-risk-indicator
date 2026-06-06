.PHONY: help notebook notebook-final build-final check-data api clean

help:
	@printf "Available targets:\\n"
	@printf "  notebook  Open the first marimo notebook\\n"
	@printf "  notebook-final  Open the final data-composition notebook\\n"
	@printf "  build-final     Build final/train/test CSVs from interim files\\n"
	@printf "  check-data      Run quick processed-data checks\\n"
	@printf "  api             Run the FastAPI skeleton\\n"
	@printf "  clean     Remove local Python cache files\\n"

notebook:
	marimo edit analysis/marimo/01_data_exploration.py

notebook-final:
	marimo edit analysis/marimo/04_data_composite.py

build-final:
	python scripts/build_final_dataset.py

check-data:
	python scripts/check_data.py

api:
	python scripts/run_api.py

clean:
	find . -type d -name __pycache__ -prune -exec rm -r {} +
