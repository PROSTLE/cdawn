"""B05 side step watcher (07 D134), runs in container meity_par2.

Every 60 s it logs, in /workspace/test/cdawn_runs/par_watch.tsv: wall time, the main flight's last runner time
(/main_runs/b04check_flight_*/events.jsonl, read-only) and the second flight's (newest par2_*/events.jsonl).
The main flight's lone real-time factor is its rate over the 15 wall minutes before par_chain.started.
While the chain runs, if the main flight's rate over the trailing 15 minutes (all of them after the chain started)
is under 0.9 x its lone rate at two checks in a row, it writes the reason to /workspace/test/par_stop (the stop
rule) and the chain stops its runner. It ends when the main flight logs mission_end or after 14 h.
"""
import calendar, glob, json, os, time

T = "/workspace/test"
LOG = f"{T}/cdawn_runs/par_watch.tsv"
WIN = 15 * 60


def last_t(path):
    """Largest runner time 't' in the last 64 kB of an events.jsonl, and whether mission_end is there."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 65536)); tail = f.read().decode(errors="ignore")
    except OSError:
        return None, False
    best, end = None, False
    for line in tail.splitlines()[1:] if n > 65536 else tail.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("ev") == "mission_end":
            end = True
        t = d.get("t")
        if isinstance(t, (int, float)) and t < 1e6 and (best is None or t > best):
            best = t
    return best, end


def newest(pattern):
    c = [p for p in glob.glob(pattern) if os.path.exists(p)]
    return max(c, key=os.path.getmtime) if c else None


def iso_to_epoch(path):
    try:
        return calendar.timegm(time.strptime(open(path).read().strip(), "%Y-%m-%dT%H:%M:%SZ"))
    except (OSError, ValueError):
        return None


def rate(samples, t0, t1):
    s = [x for x in samples if t0 <= x[0] <= t1 and x[1] is not None]
    if len(s) < 2 or s[-1][0] - s[0][0] < 0.8 * (t1 - t0):
        return None
    return (s[-1][1] - s[0][1]) / (s[-1][0] - s[0][0])


samples, lone, strikes, start = [], None, 0, time.time()
if not os.path.exists(LOG):
    open(LOG, "w").write("wall_utc\twall_epoch\tmain_file\tmain_t\tpar_file\tpar_t\tchain\tmain_rate_15m\tlone\tnote\n")
while time.time() - start < 14 * 3600:
    now = time.time()
    mf = newest("/main_runs/b04check_flight_*/events.jsonl")
    mt, mend = last_t(mf) if mf else (None, False)
    pf = newest(f"{T}/cdawn_runs/par2_*/events.jsonl")
    pt = last_t(pf)[0] if pf and now - os.path.getmtime(pf) < 180 else None
    samples.append((now, mt))
    c0, c1 = iso_to_epoch(f"{T}/par_chain.started"), iso_to_epoch(f"{T}/par_chain.ended")
    chain = c0 is not None and c1 is None
    if c0 is not None and lone is None:
        lone = rate(samples, c0 - WIN, c0)
    r15 = rate(samples, now - WIN, now)
    note = ""
    if chain and lone and r15 is not None and now - WIN >= c0:
        if r15 < 0.9 * lone:
            strikes += 1
            if strikes >= 2 and not os.path.exists(f"{T}/par_stop"):
                note = f"STOP main rate {r15:.4f} < 0.9 x lone {lone:.4f}"
                open(f"{T}/par_stop", "w").write(note + f" at {time.strftime('%H:%M:%S', time.gmtime())}Z\n")
        else:
            strikes = 0
    with open(LOG, "a") as f:
        f.write("\t".join(str(x) for x in (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), round(now, 1),
                                           os.path.basename(os.path.dirname(mf or "")), mt,
                                           os.path.basename(os.path.dirname(pf or "")), pt, int(chain),
                                           None if r15 is None else round(r15, 4),
                                           None if lone is None else round(lone, 4), note)) + "\n")
    if mend:
        break
    time.sleep(60)
