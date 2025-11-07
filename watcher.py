#!/usr/bin/env python3
"""
Simple log watcher for Stage 2:
- tails /var/log/nginx/shared_access.log (JSON lines)
- detects pool changes (failovers) and sends a Slack alert
- computes a rolling error rate (5xx upstream_status) and alerts if threshold exceeded
"""
import os, time, json, collections, requests, sys

LOG_PATH = "/var/log/nginx/shared_access.log"
SLACK_WEBHOOK = os.getenv("SLACK_WEBHOOK")
ERROR_THRESHOLD = float(os.getenv("ERROR_THRESHOLD", "0.5"))
WINDOW_SIZE = int(os.getenv("WINDOW_SIZE", "20"))

if not SLACK_WEBHOOK:
    print("Warning: SLACK_WEBHOOK not set. Alerts will be printed instead of sent.")

def send_slack(text):
    if not SLACK_WEBHOOK:
        print("ALERT:", text)
        return
    try:
        requests.post(SLACK_WEBHOOK, json={"text": text}, timeout=5)
    except Exception as e:
        print("Failed to send Slack alert:", e)

def follow(file):
    file.seek(0, 2)
    while True:
        line = file.readline()
        if not line:
            time.sleep(0.5)
            continue
        yield line

def parse_line(line):
    try:
        return json.loads(line)
    except Exception:
        return None

def main():
    if not os.path.exists(LOG_PATH):
        print(f"Waiting for {LOG_PATH} to be created...")
        while not os.path.exists(LOG_PATH):
            time.sleep(0.5)

    last_pool = None
    window = collections.deque(maxlen=WINDOW_SIZE)

    with open(LOG_PATH, "r") as f:
        for line in follow(f):
            obj = parse_line(line)
            if not obj:
                continue
            pool = obj.get("pool", "unknown")
            upstream_status = str(obj.get("upstream_status", ""))

            # Normalize multiple statuses
            if "," in upstream_status:
                upstream_status = upstream_status.strip().split(",")[-1].strip()

            try:
                status_code = int(upstream_status)
            except:
                try:
                    status_code = int(obj.get("status", 0))
                except:
                    status_code = 0

            # Detect failover
            if last_pool is None:
                last_pool = pool
            elif pool != last_pool:
                send_slack(f"Failover detected: served pool changed from *{last_pool}* → *{pool}*")
                last_pool = pool

            # Track rolling error rate
            window.append(1 if 500 <= status_code < 600 else 0)
            if len(window) == WINDOW_SIZE:
                err_rate = sum(window) / WINDOW_SIZE
                if err_rate >= ERROR_THRESHOLD:
                    send_slack(f"High upstream error rate: {err_rate*100:.1f}% over last {WINDOW_SIZE} requests.")
                    window.clear()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
