# C-DAWN twin, console and batch runner (docs/05 W3.0). The organisers run a Docker container and
# nothing else [S59]; this image is the fallback submission. Builds for linux/amd64 and linux/arm64.
#
#   docker build -t cdawn .
#   scripts/run.sh console | tests | batch [batch args]
#
# No network is needed at run time: dependencies are installed at build time and three.js is
# vendored in web/vendor.
FROM python:3.13.4-slim-bookworm

ARG CDAWN_CODE_VERSION=unknown
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CDAWN_HOST=0.0.0.0 \
    CDAWN_PORT=8765 \
    CDAWN_CODE_VERSION=${CDAWN_CODE_VERSION}

WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY cdawn ./cdawn
COPY scenarios ./scenarios
COPY web ./web
COPY tests ./tests
COPY tools ./tools
COPY docs ./docs
COPY README.md CLAUDE.md ./
COPY scripts/entrypoint.sh /usr/local/bin/cdawn-entrypoint

# non-root. run.sh starts the container with the host user's uid so files in a mounted folder belong
# to the host user; /app is writable by any uid because the container is throw-away and the fair-play
# audit test writes a probe file into the source tree (tests/test_fairplay.py)
RUN useradd --create-home --uid 1000 cdawn \
    && mkdir -p /app/runs /out \
    && chmod -R a+rwX /app \
    && chmod 1777 /app/runs /out \
    && chmod 755 /usr/local/bin/cdawn-entrypoint
USER cdawn

EXPOSE 8765
ENTRYPOINT ["cdawn-entrypoint"]
CMD ["console"]
