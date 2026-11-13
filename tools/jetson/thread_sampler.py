#!/usr/bin/env python3
"""Passive per-thread CPU sampler for the Mono process (Jetson J5; no ROS, no effect on the pipeline).
Every 0.5 s reads /proc/<pid>/task/*/stat and /proc/<pid>/status. Columns: wall, tid, comm, utime_s, stime_s, rss_mb.
ORB-SLAM3 monocular tracks inside the ROS image callback on Mono's main thread (tid == pid), so the main thread's
CPU time per received frame is the tracking-CPU proxy (C7 counters time loop closing only).
Usage: thread_sampler.py <out_csv> <process name, e.g. Mono or Mono_noviewer>"""
import sys, os, time
out, name = sys.argv[1], sys.argv[2]
tck = os.sysconf('SC_CLK_TCK')
def find():
    for p in os.listdir('/proc'):
        if p.isdigit():
            try:
                if open(f'/proc/{p}/comm').read().strip() == name[:15]: return int(p)
            except OSError: pass
pid = None
while pid is None:
    pid = find(); time.sleep(0.2)
f = open(out, 'w', buffering=1); f.write('wall,tid,comm,utime_s,stime_s,rss_mb\n')
while os.path.exists(f'/proc/{pid}'):
    w = time.time()
    try:
        rss = [int(l.split()[1]) for l in open(f'/proc/{pid}/status') if l.startswith('VmRSS')][0] / 1024
        for t in os.listdir(f'/proc/{pid}/task'):
            s = open(f'/proc/{pid}/task/{t}/stat').read(); r = s.rfind(')')
            comm = s[s.find('(') + 1:r]; x = s[r + 2:].split()
            f.write(f'{w:.3f},{t},{comm},{int(x[11]) / tck:.2f},{int(x[12]) / tck:.2f},{rss:.0f}\n')
    except (OSError, IndexError): pass
    time.sleep(0.5)
