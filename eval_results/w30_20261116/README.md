# w30_20261116 — B01 Part 3 (05 W3.0) Docker image gates

Machine: macOS arm64 (Docker Desktop 29.7.2, buildx with linux/amd64 emulation). Image built from `5e20fee`.

| Gate | Command | File | Result |
|---|---|---|---|
| 1a native build | `docker build --build-arg CDAWN_CODE_VERSION=5e20fee -t cdawn .` | `build_native.txt` | exit 0, linux/arm64 image, 121 MB |
| 1b amd64 build | `docker buildx build --platform linux/amd64 --build-arg CDAWN_CODE_VERSION=5e20fee -t cdawn:amd64 --load .` | `build_amd64.txt` | exit 0, linux/amd64 image, 123 MB |
| 2 console | `CDAWN_PORT=8799 scripts/run.sh console`, then `curl -i http://localhost:8799/` | `console_curl.txt` | HTTP 200, `<title>C-DAWN Console</title>` |
| 3 tests | `scripts/run.sh tests` (arm64 image) | `tests_native.txt` | 94 passed, exit 0 |
| 3b amd64 smoke | `docker run --platform linux/amd64 cdawn:amd64 tests <5 files>` | `tests_amd64_subset.txt` | 29 passed on `x86_64` (emulated); the full suite was not run under emulation |
| 4 batch | `CDAWN_PARAMS=params_rcomm100.yaml scripts/run.sh batch --seeds 1 --profiles baseline --keep-logs --workers 1` | `batch_docker.txt`, `docker_batch_runs.jsonl`, `docker_batch_summary.md` | `runs.jsonl`, `summary.md` and `logs/` written to the mounted `./out/batch_<stamp>/` on the host |
| 5 params | same run | `provenance.txt` | provenance `params.R_COMM` = 100.0, `params_path` = `/params/params.yaml`, `code_version` = `5e20fee` |
| 6 README | "Run it" section | `README.md` (repo root) | three Docker commands added |
