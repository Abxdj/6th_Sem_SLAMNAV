| run | arm | exit | traj saved | maps created | merges | loops | accepted (list/src) | live maps: KFs per session | ATE Sim3 per live map (m) | Mono drop % |
|---|---|---|---|---|---|---|---|---|---|---|
| XJ_MH0205_r1 | none | 0 | yes | 2 | 0 | 1 | loop/dbow2 | 256/0; 0/278 | 0.036; 0.066 | 0.53 |
| XJ_MH0205_r1 | resnet18 | 0 | yes | 2 | 1 | 1 | merge/ext, loop/dbow2 | 241/253 | 0.093 | 0.55 |
| XJ_MH0205_r2 | none | 0 | yes | 2 | 0 | 0 | — | 249/0; 0/259 | 0.039; 0.060 | 0.6 |
| XJ_MH0205_r2 | resnet18 | 0 | yes | 2 | 1 | 1 | merge/dbow2, loop/dbow2 | 241/245 | 0.062 | 0.53 |
| XJ_MH0205_r3 | none | 0 | yes | 2 | 0 | 0 | — | 251/0; 0/257 | 0.038; 0.052 | 0.6 |
| XJ_MH0205_r3 | resnet18 | 0 | yes | 2 | 1 | 1 | merge/ext, loop/dbow2 | 239/248 | 0.119 | 0.58 |

| run | received | drop_dup_with_dbow2 | abort_near | sim3_fail | geom_pass_not_best | geom_pass_best | accepted_merge | sum of level-1 outcomes (= received?) | redirected | redirect_hops | to_loop_list | to_merge_list | counters from |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XJ_MH0205_r1_resnet18 | 23 | 0 | 5 | 17 | 0 | 1 | 1 | 23 | 2 | 2 | 8 | 15 | final |
| XJ_MH0205_r2_resnet18 | 21 | 1 | 6 | 13 | 1 | 0 | 0 | 21 | 5 | 5 | 6 | 14 | final |
| XJ_MH0205_r3_resnet18 | 15 | 0 | 5 | 9 | 0 | 1 | 1 | 15 | 3 | 3 | 5 | 10 | final |
