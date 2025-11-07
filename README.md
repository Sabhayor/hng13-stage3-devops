# Stage 2 - Operational Visibility & Alerting

## Overview
This setup extends the Stage 2 deployment by adding real-time operational visibility through Nginx structured JSON logs and an alerting watcher service.

The watcher monitors Nginx logs for failovers or high error rates and sends actionable alerts to Slack.

---

## 🚀 Setup Instructions

### 1️⃣ Prerequisites
- Docker and Docker Compose installed
- Slack webhook URL

### 2️⃣ Clone and setup environment
```bash
git clone https://github.com/sabhayor/hng13-stage2-devops-main.git
cd hng13-stage2-devops-main
cp .env.example .env
```

Fill the `.env` file with your values (Slack webhook optional).

### 3️⃣ Start the stack
```bash
docker compose up -d
```

This will start:
- `nginx` (serving requests and logging structured JSON)
- `app_blue` and `app_green` (the two pools)
- `alert_watcher` (Python process tailing logs and sending alerts)

### 4️⃣ Chaos testing / failover simulation
You can simulate traffic and failures to verify alerting:

#### Simulate normal traffic
```bash
curl http://localhost:8080/
```

#### Simulate failover
Switch the active pool:
```bash
export ACTIVE_POOL=green
docker compose up -d nginx
```
Nginx reloads with green as the primary. The watcher detects the pool change and sends a *failover detected* alert.

#### Simulate upstream errors
You can temporarily stop one app:
```bash
docker stop app_blue
```
Requests will fail over to green. If the 5xx rate exceeds the threshold, you’ll see a *high error rate* alert.

---

## 🔍 Logs and Verification

### View Nginx logs
```bash
docker exec -it nginx tail -f /var/log/nginx/shared_access.log
```

### View watcher logs
```bash
docker logs -f alert_watcher
```

- Failover detected → Slack message like:  
  `Failover detected: served pool changed from blue → green`

- High error rate → Slack message like:  
  `High upstream error rate: 60.0% over last 20 requests.`

If `SLACK_WEBHOOK` is empty, the watcher prints alerts to its logs instead.

---


## ✅ Verification Checklist

| Check | Description |
|-------|--------------|
| ✅ | Nginx structured JSON logs visible |
| ✅ | Watcher container running |
| ✅ | Slack alerts received for failover |
| ✅ | Slack alerts received for high error rate |

---

## 🧰 Troubleshooting

| Issue | Action |
|--------|---------|
| No Slack alerts | Ensure `SLACK_WEBHOOK` in `.env` is correct |
| Watcher restarts repeatedly | Check `shared_access.log` volume mapping |
| Logs not found | Ensure `nginx_logs` volume is shared with watcher |
