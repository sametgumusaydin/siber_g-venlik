from collections import defaultdict

logs = [
    ("10:00", "192.168.1.10", "student", "SUCCESS"),
    ("10:01", "192.168.1.20", "admin", "FAILED"),
    ("10:02", "192.168.1.20", "admin", "FAILED"),
    ("10:03", "192.168.1.20", "admin", "FAILED"),
    ("10:04", "192.168.1.20", "admin", "FAILED"),
    ("10:05", "192.168.1.20", "admin", "FAILED"),
    ("10:06", "192.168.1.20", "admin", "SUCCESS"),
    ("10:07", "192.168.1.30", "student", "SUCCESS"),
]

failed = defaultdict(int)
threshold = 5

for time, ip, user, status in logs:

    print(time, ip, user, status)

    key = (ip, user)

    if status == "FAILED":
        failed[key] += 1

        if failed[key] == threshold:
            print("[ALERT] Supheli giris denemeleri:", ip)

    elif status == "SUCCESS":

        if failed[key] >= threshold:
            print("[HIGH RISK] Basarisiz denemelerden "
                  "sonra basarili giris:", ip)

        failed[key] = 0