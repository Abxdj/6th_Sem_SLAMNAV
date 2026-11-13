#!/bin/bash
# J1 round trip: host (venv rospy) publishes /slamnav_ping (std_msgs/String) and an Image; container echoes both.
docker exec slamnav tmux new-session -d -s core "source /opt/ros/noetic/setup.bash; roscore"
sleep 7
docker exec slamnav bash -c "source /opt/ros/noetic/setup.bash; timeout 25 rostopic echo -n 1 /slamnav_ping" > ~/slamnav/logs/rt_ping.txt 2>&1 &
docker exec slamnav bash -c "source /opt/ros/noetic/setup.bash; timeout 25 rostopic echo -n 1 --noarr /slamnav_img" > ~/slamnav/logs/rt_img.txt 2>&1 &
sleep 4
source ~/slamnav/ros1env.sh
python - <<'PY'
import rospy, time
from std_msgs.msg import String
from sensor_msgs.msg import Image
rospy.init_node('rt', anonymous=True)
p = rospy.Publisher('/slamnav_ping', String, queue_size=1); q = rospy.Publisher('/slamnav_img', Image, queue_size=1)
for i in range(10):
    p.publish(String('host->container ok')); m = Image(height=2, width=3, encoding='mono8', step=3, data=bytes(6)); q.publish(m); time.sleep(0.5)
PY
wait
echo "--- ping:"; cat ~/slamnav/logs/rt_ping.txt; echo "--- img:"; grep -E "height|width|encoding" ~/slamnav/logs/rt_img.txt
