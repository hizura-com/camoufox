"""Runs a command and samples every browser process under it every 0.25 s, labelled by Firefox
process kind (parent, gpu, socket, rdd, utility, web, webIsolated=<site>, ...). Prints per-kind
CPU seconds, summed peak memory and process count, plus the browser totals.

  python3 profile.py [--json out.json] [--out stdout.txt] -- <command...>
"""
import json, resource, subprocess, sys, time

def snapshot():
    out = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,rss=,time=,args="], capture_output=True, text=True).stdout
    procs = {}
    for line in out.splitlines():
        p = line.split(None, 4)
        if len(p) < 5: continue
        procs[int(p[0])] = (int(p[1]), int(p[2]), p[3], p[4])
    return procs

def tree(procs, root):
    keep, frontier = {}, [root]
    while frontier:
        pid = frontier.pop()
        if pid in procs and pid not in keep:
            keep[pid] = procs[pid]
            frontier += [c for c, v in procs.items() if v[0] == pid]
    return keep

def secs(t):
    parts = t.split(":")
    s = 0.0
    for x in parts: s = s * 60 + float(x)
    return s

def kind(args):
    a = args.lower()
    if a.startswith("/bin/sh") or a.startswith("sh "): return None  # the launch wrapper
    if a.startswith("("): return "exiting"
    if "plugin-container" in a or "-contentproc" in a: return args.strip().split()[-1]  # tab, socket, rdd, gpu, utility
    if "node" in a.split()[0]: return None  # Playwright's driver
    if "camoufox" in a or "firefox" in a: return "parent"
    return None

cmd_at = sys.argv.index("--")
out_json = out_txt = None
if "--json" in sys.argv[:cmd_at]: out_json = sys.argv[sys.argv.index("--json") + 1]
if "--out" in sys.argv[:cmd_at]: out_txt = sys.argv[sys.argv.index("--out") + 1]
cmd = sys.argv[cmd_at + 1:]
t0 = time.time()
proc = subprocess.Popen(cmd, stdout=open(out_txt, "w") if out_txt else subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
cpu, peak_each, kinds, seen = {}, {}, {}, set()
peak_total = 0
while proc.poll() is None:
    procs = snapshot()
    total = 0
    for pid, (ppid, kb, t, args) in tree(procs, proc.pid).items():
        k = kind(args)
        if k is None: continue
        if k != "exiting" or pid not in kinds: kinds[pid] = k
        cpu[pid] = max(cpu.get(pid, 0.0), secs(t))
        peak_each[pid] = max(peak_each.get(pid, 0), kb)
        total += kb
    peak_total = max(peak_total, total)
    time.sleep(0.25)
err = proc.stderr.read()
by = {}
for pid, k in kinds.items():
    d = by.setdefault(k, {"procs": 0, "cpu_s": 0.0, "peak_mb_sum": 0})
    d["procs"] += 1; d["cpu_s"] += cpu[pid]; d["peak_mb_sum"] += peak_each[pid] / 1024
for d in by.values(): d["cpu_s"] = round(d["cpu_s"], 2); d["peak_mb_sum"] = round(d["peak_mb_sum"])
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
res = {"wall_s": round(time.time() - t0, 1), "tree_cpu_s": round(ru.ru_utime + ru.ru_stime, 2), "browser_cpu_s": round(sum(cpu.values()), 2),
       "browser_peak_mb": round(peak_total / 1024), "procs": len(kinds),
       "by_kind": dict(sorted(by.items(), key=lambda kv: -kv[1]["peak_mb_sum"])),
       "exit": proc.returncode, "stderr_tail": err[-200:]}
print(json.dumps(res, indent=1))
if out_json: open(out_json, "w").write(json.dumps(res))
