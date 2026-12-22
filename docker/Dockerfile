FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    JTMT_IN_DOCKER=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        gdal-bin \
        libgdal-dev \
        libgeos-dev \
        libproj-dev \
        proj-data \
        proj-bin \
        g++ \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml README.md /app/
COPY src /app/src
COPY tests /app/tests
COPY background_files /app/background_files
COPY create_forecast_basic /app/create_forecast_basic
COPY create_potential_aprt /app/create_potential_aprt
COPY global_functions.py project_scenario_checks.py inputs_outputs.xlsx /app/

RUN pip install --no-cache-dir -e ".[dev,aws]"

RUN useradd --create-home --uid 10001 forecast \
    && mkdir -p /tmp/pytest \
    && chown -R forecast:forecast /tmp/pytest
USER forecast
ENV PYTEST_ADDOPTS="-p no:cacheprovider"

ENTRYPOINT ["python", "-m", "jtmt_forecast"]
CMD ["--help"]
