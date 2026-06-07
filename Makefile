.PHONY: help notebook dashboard clean

help:
	@printf "Available targets:\\n"
	@printf "  notebook  Open the first marimo notebook\\n"
	@printf "  dashboard       Serve the static frontend dashboard\\n"
	@printf "  clean     Remove local Python cache files\\n"

notebook:
	marimo edit analysis/marimo/01_data_exploration.py

dashboard:
	python -m http.server 5173 --directory frontend

clean:
	find . -type d -name __pycache__ -prune -exec rm -r {} +
