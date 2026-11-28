FROM python:3.12-slim AS builder

WORKDIR /build
RUN pip install --no-cache-dir --upgrade pip build

COPY pyproject.toml LICENSE README.md ./
COPY src/ src/

RUN python -m build --wheel --outdir /wheels


FROM python:3.12-slim AS runtime

COPY --from=builder /wheels/*.whl /wheels/
RUN pip install --no-cache-dir /wheels/*.whl && rm -rf /wheels

RUN useradd --create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /data \
    && chown appuser:appuser /data

WORKDIR /data
USER appuser

ENTRYPOINT ["md2html"]
CMD ["--help"]
