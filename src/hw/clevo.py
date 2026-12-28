"""Clevo EC control through /dev/tuxedo_io, provided by tuxedo-drivers.

The request numbers are the ones a C compiler gives for tuxedo_io_ioctl.h
on 64-bit Linux.
"""

import fcntl
import os
import struct

R_HWCHECK_CL = 0x8008EC05
R_CL_FANINFO = (0x8008ED10, 0x8008ED11, 0x8008ED12)
R_CL_WEBCAM_SW = 0x8008ED13
W_CL_FANSPEED = 0x4008EE10
W_CL_FANAUTO = 0x4008EE11
W_CL_WEBCAM_SW = 0x4008EE12
W_CL_PERF_PROFILE = 0x4008EE15

PERF_PROFILES = {"quiet": 0, "power_saving": 1, "performance": 2, "entertainment": 3}

FAN_RAW_MAX = 0xFF
# The driver switches low values off or raises them to 25 %, so start there.
FAN_MIN_PERCENT = 25


class ClevoDevice:
    def __init__(self, path="/dev/tuxedo_io", ioctl=fcntl.ioctl):
        self._ioctl = ioctl
        self._fd = os.open(path, os.O_RDWR)
        if self._read(R_HWCHECK_CL) != 1:
            os.close(self._fd)
            raise OSError("tuxedo_io reports no Clevo interface")

    def close(self):
        os.close(self._fd)

    def _read(self, request):
        buf = bytearray(4)
        self._ioctl(self._fd, request, buf, True)
        return struct.unpack("=i", buf)[0]

    def _write(self, request, value):
        self._ioctl(self._fd, request, struct.pack("=I", value))

    def fans(self):
        """Return [{"percent", "temp"}] for the fans the firmware reports."""
        result = []
        for request in R_CL_FANINFO:
            info = self._read(request)
            temp = (info >> 16) & 0xFF
            if temp <= 1:
                break
            result.append({"percent": round((info & 0xFF) * 100 / FAN_RAW_MAX), "temp": temp})
        return result

    def set_fan_percents(self, percents):
        """Set fan i to percents[i]. Fans not listed keep their current duty."""
        packed = 0
        for index, request in enumerate(R_CL_FANINFO):
            if index < len(percents):
                percent = max(FAN_MIN_PERCENT, min(100, int(percents[index])))
                raw = round(percent * FAN_RAW_MAX / 100)
            else:
                raw = self._read(request) & 0xFF
            packed |= raw << (8 * index)
        self._write(W_CL_FANSPEED, packed)

    def set_fans_auto(self):
        self._write(W_CL_FANAUTO, 0x0F)

    def set_performance_profile(self, name):
        self._write(W_CL_PERF_PROFILE, PERF_PROFILES[name])

    def webcam(self):
        return bool(self._read(R_CL_WEBCAM_SW) & 1)

    def set_webcam(self, enabled):
        self._write(W_CL_WEBCAM_SW, int(bool(enabled)))
