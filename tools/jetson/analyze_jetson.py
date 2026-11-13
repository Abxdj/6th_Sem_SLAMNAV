#!/usr/bin/env python3
"""Jetson J6/J7 analysis (descriptive; no test). Run AFTER the frozen tools on the same (copied) run dirs:
  analyze_pv2.py <gt> <runs>        -> pv2_summary.json (drop %, [PROP-FINAL], accepted, session bounds)
  tables.py <runs>                  -> proposal accounting (level-1 sum = received)
  tools/jetson/posthoc_frag_runs.py -> cross-session classification (frozen posthoc_frag.run())
This script adds, per run, reusing frozen helpers where they exist:
  - merge correctness at 2 m / 45 deg: analyze_xmap2.pose_diff + kf_stamps (as Part E);
  - descriptor ms/KF from [DESC-T] (total, pre, h2d, fwd): median / p95, all KFs and excluding the first (warm-up);
  - tracking-CPU proxy: CPU ms of Mono's main thread (ROS callback = TrackMonocular) per frame Mono received, per
    /statistics window (/camera/image_raw -> /Mono, delivered); median / p95 over windows with delivered > 0;
  - Mono process: mean CPU % (all threads), peak RSS; per-thread CPU seconds;
  - tegrastats: peak RAM used, peak/mean GR3D %, max temperature per sensor; NEAR_THROTTLE if any >= 90 C
    (passive trip 99 C; a lower passive trip at 70 C is also reported).
Usage: analyze_jetson.py <out_json> <gt_tum> <run_dir> [<run_dir> ...]
"""
import sys, os, re, json, csv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'proposal_v2'))
import analyze_xmap2 as AX  # noqa: E402  (frozen; pose_diff, kf_stamps)
import posthoc_frag as PF   # noqa: E402  (frozen; run())

NEAR_C, TRIP_LOW_C = 90.0, 70.0


def q(v):
    v = [x for x in v if x is not None]
    if not v: return None
    return dict(n=len(v), median=round(float(np.median(v)), 3), p95=round(float(np.percentile(v, 95)), 3),
                mean=round(float(np.mean(v)), 3), max=round(float(np.max(v)), 3))


def desc_t(run):
    p = f'{run}/desc.log'
    if not os.path.exists(p): return None
    rows = []
    for l in open(p, errors='replace'):
        m = re.search(r'\[DESC-T\] kf=(\d+) ms=([\d.]+)(?: pre=([\d.]+) h2d=([\d.]+) fwd=([\d.]+))?', l)
        if m: rows.append([float(x) if x else None for x in m.groups()])
    if not rows: return dict(n=0)
    out = {}
    for i, k in ((1, 'total'), (2, 'pre'), (3, 'h2d'), (4, 'fwd')):
        out[k] = q([r[i] for r in rows]); out[k + '_excl_first'] = q([r[i] for r in rows[1:]])
    out['first_kf_ms'] = rows[0][1]
    return out


def tracking_proxy(run):
    tp, sp = f'{run}/threads.csv', f'{run}/topicstats.csv'
    if not (os.path.exists(tp) and os.path.exists(sp)): return None
    T = list(csv.DictReader(open(tp)))
    if not T: return None
    main = min(int(r['tid']) for r in T)
    walls = sorted({float(r['wall']) for r in T})
    cpu_main = {float(r['wall']): float(r['utime_s']) + float(r['stime_s']) for r in T if int(r['tid']) == main}
    tot = {}
    per_thread = {}
    rss = []
    for r in T:
        w = float(r['wall']); c = float(r['utime_s']) + float(r['stime_s'])
        tot[w] = tot.get(w, 0.0) + c; per_thread[(int(r['tid']), r['comm'])] = c; rss.append(float(r['rss_mb']))
    wm = np.array(sorted(cpu_main)); cm = np.array([cpu_main[w] for w in wm])
    S = [r for r in csv.DictReader(open(sp)) if r['topic'] == '/camera/image_raw' and r['subscriber'] == '/Mono']
    per_win, dl_tot = [], 0
    for r in S:
        d = int(r['delivered']); w1 = float(r['wall']); w0 = w1 - float(r['window_s'])
        if d <= 0 or w0 < wm[0] or w1 > wm[-1]: continue
        dc = float(np.interp(w1, wm, cm) - np.interp(w0, wm, cm))
        per_win.append(1000.0 * dc / d); dl_tot += d
    wt = np.array(walls); ct = np.array([tot[w] for w in walls])
    dur = wt[-1] - wt[0] if len(wt) > 1 else None
    return dict(main_tid=main, ms_per_frame_windows=q(per_win),
                ms_per_frame_overall=round(1000.0 * (cm[-1] - cm[0]) / dl_tot, 3) if dl_tot else None,
                frames_in_windows=dl_tot, mono_cpu_pct_mean=round(100.0 * (ct[-1] - ct[0]) / dur, 1) if dur else None,
                mono_rss_peak_mb=round(max(rss), 0), mono_wall_s=round(dur, 1) if dur else None,
                thread_cpu_s_top=sorted(([f'{t}:{c}', round(v, 1)] for (t, c), v in per_thread.items()),
                                        key=lambda x: -x[1])[:6])


TEMP = re.compile(r'(\w+)@([\d.]+)C')


def tegra(run):
    p = f'{run}/tegrastats.log'
    if not os.path.exists(p): return None
    ram, gr, cpu, temps, vin = [], [], [], {}, []
    for l in open(p, errors='replace'):
        m = re.search(r'RAM (\d+)/(\d+)MB', l)
        if m: ram.append(int(m[1])); ram_tot = int(m[2])
        m = re.search(r'GR3D_FREQ (\d+)%', l)
        if m: gr.append(int(m[1]))
        m = re.search(r'CPU \[([^\]]+)\]', l)
        if m: cpu.append(np.mean([float(x.split('%')[0]) for x in m[1].split(',') if '%' in x]))
        for k, v in TEMP.findall(l): temps.setdefault(k, []).append(float(v))
        m = re.search(r'VDD_IN (\d+)mW', l)
        if m: vin.append(int(m[1]))
    tmax = {k: max(v) for k, v in temps.items()}
    hot = max(tmax.values()) if tmax else None
    return dict(samples=len(ram), ram_used_peak_mb=max(ram) if ram else None, ram_total_mb=ram_tot if ram else None,
                gr3d_peak_pct=max(gr) if gr else None, gr3d_mean_pct=round(float(np.mean(gr)), 1) if gr else None,
                cpu_mean_pct_all_cores=round(float(np.mean(cpu)), 1) if cpu else None, temp_max_c=tmax,
                vdd_in_mean_mw=round(float(np.mean(vin))) if vin else None,
                near_throttle=bool(hot is not None and hot >= NEAR_C), above_70c_trip=bool(hot is not None and hot >= TRIP_LOW_C))


def meta(run):
    d = {}
    for l in open(f'{run}/meta.txt', errors='replace'):
        if '=' in l: k, v = l.rstrip('\n').split('=', 1); d.setdefault(k, v)
    return d


def main():
    G = np.loadtxt(os.path.expanduser(sys.argv[2]))
    out = {'note': 'descriptive, Jetson; n = 3 per arm in J7; no test', 'runs': {}}
    for run in sys.argv[3:]:
        run = run.rstrip('/'); name = os.path.basename(run); M = meta(run)
        S = json.load(open(f'{run}/pv2_summary.json')) if os.path.exists(f'{run}/pv2_summary.json') else {}
        R = PF.run(run); st = AX.kf_stamps(run)
        merges = []
        for m in R['merges']:
            pd = AX.pose_diff(G, st[m['matchedKF']], st[m['curKF']]) if m['matchedKF'] in st and m['curKF'] in st else None
            merges.append(dict(m, gt_dist_ang=pd, correct_2m45=(pd is not None and pd[0] < 2.0 and pd[1] < 45)))
        cross = [m for m in merges if m['cls'] == 'cross']
        bg = open(f'{run}/bg_state_before.txt').read().splitlines()[-1] if os.path.exists(f'{run}/bg_state_before.txt') else None
        out['runs'][name] = dict(
            mode=M.get('mode'), mono=M.get('mono'), mono_exit=M.get('mono_exit'), node_md5=M.get('node_md5'),
            clean_before=bg, cross_session_merge=bool(cross), cross_correct=bool(cross) and all(m['correct_2m45'] for m in cross),
            merges=merges, n_merge_finished=R['n_merge_finished'], mono_drop_pct=S.get('mono_drop_pct'),
            prop_final=S.get('prop'), prop_src=S.get('prop_src'), live_maps=S.get('live_maps'),
            desc_t=desc_t(run), tracking=tracking_proxy(run), tegrastats=tegra(run))
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
    for n, r in out['runs'].items():
        t, g, d = r['tracking'] or {}, r['tegrastats'] or {}, r['desc_t'] or {}
        print(n, f"exit={r['mono_exit']} cross={r['cross_session_merge']} correct={r['cross_correct']} drop%={r['mono_drop_pct']}",
              f"desc_ms={(d.get('total_excl_first') or {}).get('median')}/{(d.get('total_excl_first') or {}).get('p95')}",
              f"trk_ms={(t.get('ms_per_frame_windows') or {}).get('median')}/{(t.get('ms_per_frame_windows') or {}).get('p95')}",
              f"monoCPU%={t.get('mono_cpu_pct_mean')} RAMpeak={g.get('ram_used_peak_mb')} GR3Dpeak={g.get('gr3d_peak_pct')}",
              f"Tmax={max((g.get('temp_max_c') or {0: None}).values() or [None])} near_throttle={g.get('near_throttle')}")


if __name__ == '__main__':
    main()
