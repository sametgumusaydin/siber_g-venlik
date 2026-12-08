import subprocess
import shutil
import os
import csv
import argparse

from collections import defaultdict, deque
from datetime import datetime

# ==========================================
# CONFIGURATION
# ==========================================

WINDOW = 10

THRESHOLDS = {
    "SYN": 50,
    "ICMP": 30,
    "DNS": 40,
    "HTTP": 50,
    "PORT_SCAN": 15,
    "RST": 30,
    "BROADCAST": 100,
    "HTTP_401": 5
}

events = defaultdict(deque)
ports = defaultdict(deque)
arp_table = {}
last_alert = {}

packet_count = 0
alert_count = 0

# ==========================================
# TSHARK PATH
# ==========================================

TSHARK = shutil.which("tshark")

if not TSHARK:
    TSHARK = r"C:\Program Files\Wireshark\tshark.exe"

if not os.path.isfile(TSHARK):
    raise SystemExit("TShark bulunamadi.")

# ==========================================
# COMMAND LINE ARGUMENTS
# ==========================================

parser = argparse.ArgumentParser()

group = parser.add_mutually_exclusive_group(required=True)

group.add_argument("--interface")
group.add_argument("--pcap")

args = parser.parse_args()

# ==========================================
# ALERT ENGINE
# ==========================================

def alert(timestamp, level, event, source, detail):

    global alert_count

    key = (event, source)

    # Ayni alarmi surekli yazdirma
    if key in last_alert:
        if timestamp - last_alert[key] < WINDOW:
            return

    last_alert[key] = timestamp
    alert_count += 1

    time = datetime.fromtimestamp(timestamp).isoformat()

    message = (
        f"[{time}] [{level}] "
        f"{event} | SRC={source} | {detail}"
    )

    print(message, flush=True)

    with open("siem_alerts.log", "a", encoding="utf-8") as f:
        f.write(message + "\n")


# ==========================================
# SLIDING TIME WINDOW
# ==========================================

def count_event(event, source, timestamp):

    key = (event, source)
    queue = events[key]

    queue.append(timestamp)

    while queue and queue[0] < timestamp - WINDOW:
        queue.popleft()

    return len(queue)


# ==========================================
# TSHARK FIELDS
# ==========================================

fields = [
    "frame.time_epoch",
    "eth.src",
    "eth.dst",
    "ip.src",
    "ip.dst",
    "arp.src.proto_ipv4",
    "arp.src.hw_mac",
    "tcp.srcport",
    "tcp.dstport",
    "tcp.flags.syn",
    "tcp.flags.ack",
    "tcp.flags.reset",
    "icmp.type",
    "dns.qry.name",
    "dns.flags.response",
    "http.request.method",
    "http.response.code",
    "ip.flags.mf",
    "ip.frag_offset"
]

command = [TSHARK, "-l", "-n"]

if args.pcap:
    command += ["-r", args.pcap]
else:
    command += ["-i", args.interface]

command += [
    "-T", "fields",
    "-E", "separator=,",
    "-E", "quote=d",
    "-E", "occurrence=f"
]

for field in fields:
    command += ["-e", field]

# ==========================================
# START CAPTURE
# ==========================================

print("=" * 60)
print("MINI SIEM - NETWORK SECURITY MONITOR")
print("=" * 60)
print("Analiz baslatildi...")
print("Alarm dosyasi: siem_alerts.log")
print()

process = subprocess.Popen(
    command,
    stdout=subprocess.PIPE,
    text=True,
    encoding="utf-8",
    errors="replace",
    bufsize=1
)

try:

    for row in csv.reader(process.stdout):

        if len(row) != len(fields):
            continue

        p = dict(zip(fields, row))

        try:
            timestamp = float(p["frame.time_epoch"])
        except ValueError:
            continue

        packet_count += 1

        src = p["ip.src"]
        dst = p["ip.dst"]
        mac = p["eth.src"]

        source = src or mac or "UNKNOWN"

        # ==================================
        # 1. ARP SPOOFING
        # ==================================

        arp_ip = p["arp.src.proto_ipv4"]
        arp_mac = p["arp.src.hw_mac"]

        if arp_ip and arp_mac and arp_ip != "0.0.0.0":

            if arp_ip in arp_table:

                if arp_table[arp_ip] != arp_mac:

                    alert(
                        timestamp,
                        "HIGH",
                        "ARP_MAPPING_CHANGE",
                        arp_ip,
                        f"OLD={arp_table[arp_ip]} "
                        f"NEW={arp_mac}"
                    )

            arp_table[arp_ip] = arp_mac

        # ==================================
        # 2. BROADCAST
        # ==================================

        if p["eth.dst"].lower() == "ff:ff:ff:ff:ff:ff":

            count = count_event(
                "BROADCAST", source, timestamp
            )

            if count >= THRESHOLDS["BROADCAST"]:

                alert(
                    timestamp, "MEDIUM",
                    "BROADCAST_ACTIVITY",
                    source, f"Packets={count}"
                )

        # ==================================
        # 3. ICMP FLOOD
        # ==================================

        if p["icmp.type"]:

            count = count_event(
                "ICMP", source, timestamp
            )

            if count >= THRESHOLDS["ICMP"]:

                alert(
                    timestamp, "MEDIUM",
                    "ICMP_FLOOD_SUSPECT",
                    source, f"Packets={count}"
                )

        # ==================================
        # 4. SYN FLOOD
        # ==================================

        syn = p["tcp.flags.syn"] == "1"
        ack = p["tcp.flags.ack"] == "1"

        if syn and not ack:

            count = count_event(
                "SYN", source, timestamp
            )

            if count >= THRESHOLDS["SYN"]:

                alert(
                    timestamp, "HIGH",
                    "SYN_FLOOD_SUSPECT",
                    source, f"SYN={count}"
                )

        # ==================================
        # 5. PORT SCANNING
        # ==================================

        if syn and not ack and dst:

            port = p["tcp.dstport"]

            if port:

                key = (source, dst)
                queue = ports[key]

                queue.append((timestamp, port))

                while queue and queue[0][0] < timestamp - WINDOW:
                    queue.popleft()

                unique_ports = {
                    item[1] for item in queue
                }

                if len(unique_ports) >= THRESHOLDS["PORT_SCAN"]:

                    alert(
                        timestamp, "HIGH",
                        "PORT_SCAN_SUSPECT",
                        source,
                        f"DST={dst} "
                        f"UniquePorts={len(unique_ports)}"
                    )

        # ==================================
        # 6. TCP RESET
        # ==================================

        if p["tcp.flags.reset"] == "1":

            count = count_event(
                "RST", source, timestamp
            )

            if count >= THRESHOLDS["RST"]:

                alert(
                    timestamp, "MEDIUM",
                    "TCP_RESET_ACTIVITY",
                    source, f"RST={count}"
                )

        # ==================================
        # 7. DNS ANALYSIS
        # ==================================

        domain = p["dns.qry.name"]

        if domain and p["dns.flags.response"] == "0":

            count = count_event(
                "DNS", source, timestamp
            )

            if count >= THRESHOLDS["DNS"]:

                alert(
                    timestamp, "MEDIUM",
                    "DNS_FLOOD_SUSPECT",
                    source, f"Queries={count}"
                )

            if len(domain) > 100:

                alert(
                    timestamp, "MEDIUM",
                    "LONG_DNS_QUERY",
                    source, f"Length={len(domain)}"
                )

        # ==================================
        # 8. HTTP ANALYSIS
        # ==================================

        method = p["http.request.method"]

        if method:

            alert(
                timestamp, "LOW",
                "PLAINTEXT_HTTP",
                source, f"Method={method}"
            )

            count = count_event(
                "HTTP", source, timestamp
            )

            if count >= THRESHOLDS["HTTP"]:

                alert(
                    timestamp, "HIGH",
                    "HTTP_FLOOD_SUSPECT",
                    source, f"Requests={count}"
                )

        # ==================================
        # 9. HTTP AUTHENTICATION
        # ==================================

        if p["http.response.code"] == "401":

            client = dst or "UNKNOWN"

            count = count_event(
                "HTTP_401", client, timestamp
            )

            if count >= THRESHOLDS["HTTP_401"]:

                alert(
                    timestamp, "MEDIUM",
                    "HTTP_AUTH_FAILURE",
                    client, f"Responses401={count}"
                )

        # ==================================
        # 10. IP FRAGMENTATION
        # ==================================

        if (
            p["ip.flags.mf"] == "1"
            or p["ip.frag_offset"] not in ("", "0")
        ):

            alert(
                timestamp, "INFO",
                "IP_FRAGMENTATION",
                source,
                f"MF={p['ip.flags.mf']} "
                f"OFFSET={p['ip.frag_offset']}"
            )

        # ==================================
        # STATISTICS
        # ==================================

        if packet_count % 100 == 0:

            print(
                f"[STATISTICS] "
                f"Packets={packet_count} "
                f"Alerts={alert_count}",
                flush=True
            )

except KeyboardInterrupt:

    print("\nAnaliz durduruldu.")

finally:

    if process.poll() is None:
        process.terminate()

    process.wait()

    print("\n" + "=" * 60)
    print("SIEM ANALYSIS REPORT")
    print("=" * 60)
    print("Total Packets :", packet_count)
    print("Total Alerts  :", alert_count)
    print("Known ARP IPs :", len(arp_table))
    print("=" * 60)