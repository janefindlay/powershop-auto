import network
import time

def connect(ssid, password, timeout_s=20):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if wlan.isconnected():
        return True
    wlan.connect(ssid, password)
    for _ in range(timeout_s * 2):
        if wlan.isconnected():
            return True
        time.sleep(0.5)
    return False
