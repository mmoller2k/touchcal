# touchcal
Resistive touchscreen calibration calculator

An xinput_calibrator replacement written in Python.
It interactively generates an udev LIBINPUT_CALIBRATION_MATRIX for touchscreen calibration.

A two-pass approach first inputs five points. A second pass then logs the offsets and computes the correction matrix.

The original xinput and its calibrator only worked in xorg and no longer functions in XWayland.
Old resistive touchscreen devices like ADS7846 used xinput.
If libinput is supported it might not be detected correctly.

To activate these devices in XWayland, clone the libinput device with evsieve:

```
sudo evsieve --input /dev/input/event0 --output create-link=/dev/input/touch0
```

To calibrate the touchscreen run 'python touchcal.py' and copy the generated line to /etc/udev/rules.d
