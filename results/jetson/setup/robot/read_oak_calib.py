#!/usr/bin/env python3
"""Read the OAK factory calibration for CAM_B (left, OV7251) at 640x480 with depthai, write JSON.
Usage: read_oak_calib.py <out_json>"""
import sys, json, datetime
import depthai as dai
with dai.Device() as dev:
    c = dev.readCalibration()
    S = dai.CameraBoardSocket.CAM_B
    K = c.getCameraIntrinsics(S, 640, 480)
    D = c.getDistortionCoefficients(S)
    out = dict(
        date=datetime.datetime.now().isoformat(timespec='seconds'), depthai_version=dai.__version__,
        mxid=dev.getMxId(), device_name=dev.getDeviceName(), product_name=c.getEepromData().productName,
        board_name=c.getEepromData().boardName, eeprom_version=c.getEepromData().version,
        socket='CAM_B', sensor=dict(dev.getCameraSensorNames()).get(S), width=640, height=480,
        K=K, distortion_model=str(c.getDistortionModel(S)),
        distortion_coeffs_14=D, distortion_order='k1,k2,p1,p2,k3,k4,k5,k6,s1,s2,s3,s4,tau_x,tau_y (OpenCV rational + thin prism + tilted)',
        hfov_deg=c.getFov(S, useSpec=False), hfov_deg_spec=c.getFov(S, useSpec=True),
        K_default_resolution=c.getDefaultIntrinsics(S),
    )
json.dump(out, open(sys.argv[1], 'w'), indent=1)
print(json.dumps({k: out[k] for k in ('device_name', 'product_name', 'sensor', 'K', 'distortion_model', 'distortion_coeffs_14', 'hfov_deg', 'hfov_deg_spec', 'K_default_resolution')}, indent=1))
