#!/usr/bin/env python3
"""Save one /oak/left/image_raw frame as PNG (mono8). Usage: grab_frame.py <out_png>"""
import sys, numpy as np, cv2, rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
rclpy.init(); n = Node('slamnav_grab'); got = []
n.create_subscription(Image, '/oak/left/image_raw', lambda m: got.append(m) if not got else None, qos_profile_sensor_data)
while not got: rclpy.spin_once(n, timeout_sec=0.5)
m = got[0]; img = np.frombuffer(bytes(m.data), np.uint8).reshape(m.height, m.step)[:, :m.width]
cv2.imwrite(sys.argv[1], img); print('saved', sys.argv[1], img.shape, m.encoding, 'mean', round(float(img.mean()), 1))
