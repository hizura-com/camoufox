"""Settings matrix for any OS, driven by the public camoufox package (bench/linux_read.py):
each config's prefs are written into the browser's own camoufox.cfg as pref() lines, so they
apply at startup like Blood's user.js. Rounds interleave configs.

  python3 run_matrix.py <camoufox.cfg path> <configs.json> <rounds> <repeat> <out dir>
"""
import json, os, re, shutil, statistics, subprocess, sys
cfg_path, configs, rounds, repeat, out = sys.argv[1], json.load(open(sys.argv[2])), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
here = os.path.dirname(os.path.abspath(__file__))
os.makedirs(out, exist_ok=True)
orig = open(cfg_path).read()
urls = open(os.path.join(here, "urls.txt")).read().split() * repeat
open(os.path.join(out, "urls.txt"), "w").write("\n".join(urls))
res = {k: [] for k in configs}
try:
    for r in range(rounds):
        for name, prefs in configs.items():
            open(cfg_path, "w").write(orig + "\n// hizura bench\n" + "".join(f"pref({json.dumps(k)}, {json.dumps(v)});\n" for k, v in prefs.items()))
            js, txt = os.path.join(out, f"{name}-{r}.json"), os.path.join(out, f"{name}-{r}.txt")
            subprocess.run([sys.executable, os.path.join(here, "profile.py"), "--json", js, "--out", txt, "--",
                            sys.executable, os.path.join(here, "linux_read.py"), os.path.join(out, "urls.txt")], stdout=subprocess.DEVNULL)
            m = json.load(open(js)); text = open(txt).read()
            ok = len(re.findall(r"^== ", text, re.M)); chars = sum(int(x) for x in re.findall(r"text=(\d+)", text))
            res[name].append((m["wall_s"], m["browser_cpu_s"], m["tree_cpu_s"], m["browser_peak_mb"], m["procs"], ok, chars))
            print(f"round {r} {name}: wall {m['wall_s']} browser_cpu {m['browser_cpu_s']} tree_cpu {m['tree_cpu_s']} peak {m['browser_peak_mb']} procs {m['procs']} ok {ok} chars {chars}", flush=True)
finally:
    open(cfg_path, "w").write(orig)
lines = ["config            wall  brCPU  treeCPU  peakMB procs  ok    chars"]
for name, rows in res.items():
    med = lambda i: statistics.median(x[i] for x in rows)
    lines.append(f"{name:16s} {med(0):5.1f} {med(1):6.1f} {med(2):8.1f} {med(3):7.0f} {med(4):5.0f} {min(x[5] for x in rows):3d} {med(6):8.0f}")
print("\n".join(lines)); open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
