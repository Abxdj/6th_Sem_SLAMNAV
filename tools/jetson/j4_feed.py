#!/usr/bin/env python3
"""J4 feeder: publish each <dir>/NN.png as mono8 on /camera/image_raw (stamp 1000+NN s), then
[NN, stamp, 0] on /orb_slam3/new_keyframe, as the harness wiring does. Image msg built by hand (no cv_bridge),
identically on laptop and Jetson. Usage: j4_feed.py <dir>"""
import sys, glob, os, time
import numpy as np, cv2, rospy
from sensor_msgs.msg import Image
from std_msgs.msg import Float64MultiArray
rospy.init_node('j4_feed')
pi = rospy.Publisher('/camera/image_raw', Image, queue_size=50)
pk = rospy.Publisher('/orb_slam3/new_keyframe', Float64MultiArray, queue_size=50)
time.sleep(3)
for p in sorted(glob.glob(os.path.join(sys.argv[1], '[0-9][0-9].png'))):
    k = int(os.path.basename(p)[:2]); img = cv2.imread(p, cv2.IMREAD_UNCHANGED); assert img.ndim == 2
    m = Image(); m.header.stamp = rospy.Time.from_sec(1000.0 + k); m.height, m.width = img.shape
    m.encoding = 'mono8'; m.is_bigendian = 0; m.step = img.shape[1]; m.data = img.tobytes()
    pi.publish(m); time.sleep(0.3)
    pk.publish(Float64MultiArray(data=[float(k), 1000.0 + k, 0.0])); time.sleep(0.7)
print('fed', k + 1)
