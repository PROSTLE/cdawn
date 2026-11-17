# W2.5 (first half) — our dependencies inside the organisers' container (2026-11-17)

Brief [B03](../../docs/briefs/B03_apron_and_fleet_scaling_in_uavsim.md) step 3, decision 07 D56.
`requirements-uavsim.txt` pins what our code needs beyond the organisers' image: only
**scipy 1.15.3** (their image ships Python 3.10.12, numpy 2.2.6 and Ubuntu's scipy 1.8.0, which
does not import with that numpy). `scripts/install_in_container.sh` installs it with
`pip --no-deps --upgrade --target <folder>` into a folder of our own and never touches the image's
packages; their numpy, OpenCV, pymavlink, PyYAML and pytest are used as shipped.

## From a fresh container, on the simulator machine (x86-64)

Image `theamanansari/meity-uav-challenge:latest`, created 2026-10-13, digest on this machine
`sha256:d72f77cf9d841cfb351b0e49cce279803fde94f1bb1784b9334eef20e04d098f` (see the note below).
A new container with the organisers' repository mounted **read-only** at `/workspace` (our code in
`test/cdawn`, synced from this repository at `4d1b8f1` plus these two files), so nothing could be
written outside the container:

```bash
docker run -d --name cdawn_fresh -e PYTHONDONTWRITEBYTECODE=1 \
    -v $HOME/pushpak/meity_grand_challenge:/workspace:ro -w /workspace/test/cdawn \
    theamanansari/meity-uav-challenge:latest sleep infinity
docker exec cdawn_fresh bash -c 'bash scripts/install_in_container.sh /tmp/deps'
docker exec cdawn_fresh bash -c 'source /opt/ros/humble/setup.bash && \
    PYTHONPATH=/tmp/deps:$PYTHONPATH python3 -m pytest -q -p no:cacheprovider tests/test_uavsim_*.py'
docker rm -f cdawn_fresh
```

Output, verbatim:

```
$ ls /tmp/deps
ls: cannot access '/tmp/deps': No such file or directory
$ bash scripts/install_in_container.sh /tmp/deps
python 3.10.12 | numpy 2.2.6 | scipy 1.15.3 from /tmp/deps | opencv 5.0.0 | yaml 5.4.1
installed into /tmp/deps
exit=0
$ PYTHONPATH=/tmp/deps:$PYTHONPATH python3 -m pytest -q tests/test_uavsim_*.py
...............................                                          [100%]
31 passed in 1.04s
exit=0
pytest 6.2.5
```

The install takes about 3 s (pip downloads one wheel). Two faults found and fixed on the way: the
script's `set -u` broke ROS's `setup.bash` (it reads unset variables), and a second run warned
about the existing folder until `--upgrade` was added. In the real container the folder is
`/workspace/test/cdawn_deps` (the script's default), and every command that runs our code starts
with `source /opt/ros/humble/setup.bash` and `export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH`
(prepend: ROS 2's own entries must stay).

**Image digest.** docs/10 §2 recorded `sha256:fffd75d1…` on 2026-11-16; the image on this machine,
same tag and creation date, reports `d72f77cf…` as both its id and its repository digest. It was
copied in with `skopeo` when Docker Hub's DNS failed (docs/10 §2), which can rewrite the manifest.
Checked the same day: verified 2026-11-17: the contents are the published image's — all 31 layer ids (`rootfs.diff_ids` of Docker Hub's config `sha256:4ca40d4a…dac5a7` against `docker image inspect` on the machine) are identical; only the manifest digest differs, because `skopeo` re-packed the manifest.

Not done here: the other half of W2.5 (a one-command start of our whole stack and a one-page
runbook) belongs to B05.
