#!/usr/bin/env python3
"""Make the session-2 slam_toolbox config for one pair: our mapping copy (identical to arjuna_slam's) with ONLY
mode: mapping -> localization and map_file_name added (session 1's serialized map, no extension). Prints the diff.
Usage: make_loc_config.py <pair>   -> ~/slamnav/robot/config/slam_localization_<pair>.yaml"""
import sys, os, difflib
pair = sys.argv[1]
src = os.path.expanduser('~/slamnav/robot/config/slam_mapping.yaml')
dst = os.path.expanduser(f'~/slamnav/robot/config/slam_localization_{pair}.yaml')
mapf = os.path.expanduser(f'~/slamnav/robot/maps/{pair}_s1')
if not os.path.exists(mapf + '.posegraph'): sys.exit(f'missing {mapf}.posegraph (serialize session 1 first)')
a = open(src).read().splitlines(keepends=True)
assert sum(l.strip() == 'mode: mapping' for l in a) == 1
b = [l.replace('mode: mapping', 'mode: localization') for l in a]
i = next(k for k, l in enumerate(b) if l.strip() == 'mode: localization')
b.insert(i + 1, b[i].replace('mode: localization', f'map_file_name: {mapf}'))   # same indentation
open(dst, 'w').writelines(b)
sys.stdout.writelines(difflib.unified_diff(a, b, 'slam_mapping.yaml', os.path.basename(dst)))
