.PHONY: setup data quick all app test
setup:
	pip install -r requirements.txt
data:
	python scripts/make_synthetic_data.py
quick:
	python run_all.py --quick
all:
	python run_all.py
app:
	streamlit run app/streamlit_app.py
test:
	pytest
