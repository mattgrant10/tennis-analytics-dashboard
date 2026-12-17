# Tennis analytics dashboard

A local Streamlit application for inspecting match records. The [mock source](src/tennis_analytics/data_ingestion/mock_source.py) lets you follow a fixture through normalisation and display without a live feed.

```sh
python -m pip install -e . -r requirements/base.txt -r requirements/analytics.txt -r requirements/dashboard.txt
python -m streamlit run dashboard/app.py
```

Install pytest and run `python -m pytest tests` for the ingestion, computation and model checks.

The [probability panel](src/tennis_analytics/models/win_probability.py) uses illustrative coefficients for rank difference, recent points and break-point state. Missing rankings produce an unavailable result. The [pipeline](src/tennis_analytics/pipeline.py) assembles the dashboard payload. See [architecture](docs/architecture.md) for the provider interface.
