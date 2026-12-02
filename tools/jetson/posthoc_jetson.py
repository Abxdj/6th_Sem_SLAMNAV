#!/usr/bin/env python3
"""POST HOC (not pre-registered): merged-map alignment of the J7 injection merges, by the POSTHOC_E method.

Thin wrapper over the FROZEN tools/proposal_v2/posthoc_e.py (md5 11cf838c...): it checks the md5, imports the module
and calls its own diff(), assoc(), own_fit() and merge_profile() exactly as posthoc_e.main() does for each accepted
merge (main() itself hardcodes the laptop Part E run dirs, so it is not called). Nothing is re-run.

Unmerged baseline ("session 2 without a merge"): POSTHOC_E defines it as the own-fit RMSE of the session-2 segment
after a nominal 31.5 s; that computation was not committed as code, so it is reproduced here (unmerged_s2_own_fit) and
checked against POSTHOC_E's published MH0205 numbers (20 runs, median 0.054, max 0.118).

Usage: posthoc_jetson.py <gt_tum> <out_json> --check <partE_runs_dir> --runs <run_dir> [<run_dir> ...]
"""
import sys, os, json, glob, re, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PV2 = os.path.join(HERE, '..', 'proposal_v2')
FROZEN_MD5 = '11cf838ce7bb14e37fc31385d485d4e3'
md5 = hashlib.md5(open(os.path.join(PV2, 'posthoc_e.py'), 'rb').read()).hexdigest()
if md5 != FROZEN_MD5:
    sys.exit(f'posthoc_e.py md5 {md5} != frozen {FROZEN_MD5}')
sys.path.insert(0, PV2)
import posthoc_e as PE  # noqa: E402
from analyze_xmap2 import kf_stamps  # noqa: E402

NOMINAL_MERGE_S = 31.5


def merged(run, G):
    """Per accepted merge, the same record posthoc_e.main() builds."""
    d = json.load(open(f'{run}/pv2_summary.json')); b = d['session_bounds']; out = []
    for x in d['accepted']:
        if x['list'] != 'merge': continue
        st = kf_stamps(run); c, m = int(x['curKF']), int(x['matchedKF'])
        dd = PE.diff(G, st[m], st[c]); mp = PE.merge_profile(run, G, b, st[c])
        out.append(dict(src=x['src'], matchedKF=m, curKF=c, merge_dist=round(dd[0], 3), merge_ang=round(dd[1], 1),
                        t_into_s2=round(st[c] - b[1][0], 1), n_merges=d['counts_log']['merge'],
                        loops_after=sum(1 for y in d['accepted'] if y['list'] == 'loop'), **(mp or {})))
    return out


def unmerged_s2_own_fit(run, G):
    """Own-fit RMSE of the session-2 segment after a nominal 31.5 s, in the map holding most session-2 KFs."""
    d = json.load(open(f'{run}/pv2_summary.json')); (a1, b1), (a2, b2) = d['session_bounds']
    A = np.loadtxt(f'{run}/KeyFrameTrajectory_allmaps.txt', ndmin=2); best = None
    for mid in np.unique(A[:, 0]):
        T = A[A[:, 0] == mid][:, 1:]; n2 = ((T[:, 0] >= a2 - 1) & (T[:, 0] <= b2 + 1)).sum()
        if n2 and (best is None or n2 > best[0]): best = (n2, T)
    if best is None: return None
    T = best[1][np.argsort(best[1][:, 0])]
    P, Q, ts = PE.assoc(T, G)
    sel = ts >= a2 + NOMINAL_MERGE_S
    return PE.own_fit(P[sel], Q[sel])[0]


def main():
    a = sys.argv[1:]
    G = np.loadtxt(os.path.expanduser(a[0])); outp = a[1]
    pe_dir = a[a.index('--check') + 1]; runs = a[a.index('--runs') + 1:]
    res = {'note': 'POST HOC, not pre-registered; POSTHOC_E method via frozen posthoc_e.py', 'posthoc_e_md5': md5}
    # --- reproduction checks against POSTHOC_E (Part E, MH0205) ---
    r1 = merged(f'{pe_dir}/XE_MH0205_r1_resnet18', G)[0]
    res['check_partE_MH0205_r1'] = {k: r1[k] for k in ('merge_dist', 'merge_ang', 't_into_s2', 's1_anchored_err', 'own_fit_s2_pre', 'own_fit_s2_post')}
    um = []
    for arm in ('none', 'load_only', 'resnet18'):
        for r in sorted(glob.glob(f'{pe_dir}/XE_MH0205_r*_{arm}')):
            d = json.load(open(f'{r}/pv2_summary.json'))
            if any(x['list'] == 'merge' for x in d['accepted']): continue
            um.append(unmerged_s2_own_fit(r, G))
    um = [x for x in um if x is not None]
    res['check_partE_MH0205_unmerged'] = dict(n=len(um), median=round(float(np.median(um)), 3), max=round(float(max(um)), 3))
    # --- J7 ---
    res['merged_runs'], res['unmerged_s2_own_fit'] = {}, {}
    for r in runs:
        r = r.rstrip('/'); n = os.path.basename(r)
        m = merged(r, G)
        if m: res['merged_runs'][n] = m
        else: res['unmerged_s2_own_fit'][n] = unmerged_s2_own_fit(r, G)
    json.dump(res, open(outp, 'w'), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
