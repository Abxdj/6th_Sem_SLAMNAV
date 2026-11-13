#!/bin/bash
# Background state + clean-machine check (host). Usage: bg_state.sh <out_file>. Exit 0 = clean, 1 = not clean.
# Clean: no running container except slamnav; no ollama model loaded; no robot ROS 2 stack / browser processes;
# load (1-min) < 0.5; clocks locked (cpu0..5 cur == max, GPU cur == max); MAXN_SUPER; free disk >= 8 GB.
O=$1; NC=0; why=""
{
echo "date=$(date -Iseconds)"; echo "uptime: $(uptime)"
echo "--- docker ps -a"; docker ps -a --format '{{.Names}} {{.Image}} {{.Status}}'
echo "--- ollama ps"; ollama ps 2>&1
echo "--- free -h"; free -h
echo "--- power/clocks"; nvpmodel -q 2>/dev/null | head -1
for c in 0 1 2 3 4 5; do echo "cpu$c cur=$(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_cur_freq) max=$(cat /sys/devices/system/cpu/cpu$c/cpufreq/cpuinfo_max_freq)"; done
echo "gpu cur=$(cat /sys/class/devfreq/17000000.gpu/cur_freq) max=$(cat /sys/class/devfreq/17000000.gpu/max_freq)"
echo "emc: 3.199 GHz locked (owner-reported; not readable without root)"
echo "fan pwm1=$(cat /sys/class/hwmon/hwmon0/pwm1) (owner: automatic control off)"
echo "--- temps (mC)"; for z in /sys/class/thermal/thermal_zone*; do echo "$(cat $z/type)=$(cat $z/temp 2>/dev/null)"; done
echo "--- df /"; df -h / | tail -1
echo "--- who"; who
echo "--- top CPU processes"; ps -eo pid,user,pcpu,pmem,etime,comm --sort=-pcpu | head -12
echo "--- robot / ROS 2 / browser processes"; pgrep -af "ros2|_ros2|humble|depthai|oak|firefox|chrom" | grep -v pgrep || echo none
} > "$O" 2>&1
others=$(docker ps --format '{{.Names}}' | grep -vx slamnav); [ -n "$others" ] && { NC=1; why="$why other_containers($others)"; }
[ "$(ollama ps 2>/dev/null | tail -n +2 | grep -c .)" != 0 ] && { NC=1; why="$why ollama_model_loaded"; }
pgrep -f "ros2|humble|depthai|firefox|chrom" > /dev/null && { NC=1; why="$why robot_or_browser_proc"; }
load=$(cut -d' ' -f1 /proc/loadavg); awk "BEGIN{exit !($load < 0.5)}" || { NC=1; why="$why load=$load"; }
for c in 0 1 2 3 4 5; do [ "$(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_cur_freq)" = "$(cat /sys/devices/system/cpu/cpu$c/cpufreq/cpuinfo_max_freq)" ] || { NC=1; why="$why cpu${c}_not_locked"; }; done
[ "$(cat /sys/class/devfreq/17000000.gpu/cur_freq)" = "$(cat /sys/class/devfreq/17000000.gpu/max_freq)" ] || { NC=1; why="$why gpu_not_locked"; }
nvpmodel -q 2>/dev/null | grep -q MAXN_SUPER || { NC=1; why="$why not_MAXN_SUPER"; }
[ "$(df --output=avail -k / | tail -1)" -ge 8388608 ] || { NC=1; why="$why disk_below_8GB"; }
echo "clean=$([ $NC = 0 ] && echo yes || echo no) $why" >> "$O"
tail -1 "$O"; exit $NC
