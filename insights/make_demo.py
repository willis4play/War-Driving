#!/usr/bin/env python3
"""Write simulated logs to try insights.py on: demo-travel.csv (drives) and demo-home.csv (a fixed sensor)."""
import random
from datetime import datetime, timedelta, timezone

HEAD = 'WigleWifi-1.6,appRelease=demo\nMAC,SSID,AuthMode,FirstSeen,Channel,Frequency,RSSI,CurrentLatitude,CurrentLongitude,AltitudeMeters,AccuracyMeters,RCOIs,MfgrId,Type\n'
R = random.Random(7)
mac = lambda: ':'.join(f'{R.randrange(256):02X}' for _ in range(6))
WIFI, BLE = '[WPA2-PSK-CCMP][ESS]', 'Misc [LE]'


def row(f, m, name, auth, t, sig, la, lo, ty):
    f.write(f'{m},{name},{auth},{t.astimezone(timezone.utc):%Y-%m-%d %H:%M:%S},6,2437,{int(sig)},{la:.6f},{lo:.6f},0,6,,,{ty}\n')


def travel(f):
    watch, tail, rider = '02:00:00:00:00:01', '02:00:00:00:00:02', '02:00:00:00:00:03'
    base = datetime(2026, 11, 2).astimezone()
    for day in range(10):
        for hour in ((8, 0), (13 + day % 4, 20)):
            t, la, lo = base + timedelta(days=day, hours=hour[0], minutes=hour[1]), 36.10, -115.15
            step = (.0009, .0004) if hour[0] == 8 else R.choice([(.0002, .0011), (-.0008, .0006), (.0003, -.0011)])
            for i in range(60):
                t += timedelta(seconds=20); la += step[0]; lo += step[1]
                for _ in range(3):
                    row(f, mac(), R.choice(['Home', 'Cafe', 'Office', '']) + str(R.randrange(99)), WIFI, t, -90 + R.random() * 40, la, lo, 'WIFI')
                row(f, mac(), '', BLE, t, -90 + R.random() * 30, la, lo, 'BLE')
                if i % 3 == 0:
                    row(f, watch, 'My Watch', BLE, t, -45 - R.random() * 8, la, lo, 'BLE')
                if day in (2, 5, 8) and hour[0] != 8 and 8 < i < 52 and i % 2:
                    row(f, tail, 'Unlabelled Tag', BLE, t, -62 - R.random() * 12, la, lo, 'BLE')
                if day in (1, 3, 4, 6) and hour[0] == 8 and 10 < i < 40 and i % 3 == 0:
                    row(f, rider, 'Commuter Buds', BLE, t, -75 - R.random() * 10, la, lo, 'BLE')


def home(f):
    la, lo = 36.20, -115.20
    base = datetime(2026, 11, 1, 18).astimezone()
    near = [(mac(), f'Neighbour{i}', WIFI, 'WIFI', -58 - i * 4) for i in range(6)]
    cam, visitor = (mac(), 'Porch Cam', WIFI, 'WIFI', -48), '02:00:00:00:00:09'
    for night in range(14):
        for m in range(0, 12 * 60, 2):
            t = base + timedelta(days=night, minutes=m)
            for d in near + ([cam] if night < 10 else []):
                if R.random() < .6:
                    row(f, d[0], d[1], d[2], t, d[4] + R.gauss(0, 2), la, lo, d[3])
            if R.random() < .05:
                row(f, mac(), '', BLE, t, -88 + R.random() * 12, la, lo, 'BLE')      # people walking past
            if night in (9, 11, 12) and 440 <= m <= 462:                              # about 1:20 to 1:42 AM
                row(f, visitor, 'Unknown Phone', BLE, t, -52 - R.random() * 8, la, lo, 'BLE')
            if night == 13 and 480 <= m < 540:                                        # a phone that keeps changing address
                row(f, mac(), '', BLE, t, -50 - R.random() * 8, la, lo, 'BLE')


for name, make in (('demo-travel.csv', travel), ('demo-home.csv', home)):
    with open(name, 'w', encoding='utf-8', newline='\n') as f:
        f.write(HEAD); make(f)
    print('Wrote', name)
