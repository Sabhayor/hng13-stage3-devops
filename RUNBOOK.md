# Runbook - Operational Visibility & Alerting

## Purpose
This runbook guides operators on how to interpret alerts and take corrective actions for the Stage 2 setup.

---

## 🔔 Alerts Overview

### 1️⃣ Failover Detected
**Meaning:**  
The active pool serving traffic has changed (e.g., from blue → green).

**Possible Causes:**
- Health check failed on the primary pool
- Manual switch triggered by operator

**Operator Actions:**
1. Verify that both pools are healthy:
   ```bash
   docker ps
   docker logs app_blue
   docker logs app_green
   ```
2. Confirm which pool is currently active (`ACTIVE_POOL` in `.env`).
3. If unexpected, investigate health check failures or deployment issues.
4. Communicate failover status to the team.

---

### 2️⃣ High Upstream Error Rate
**Meaning:**  
More than 50% (default threshold) of recent upstream requests resulted in 5xx errors.

**Possible Causes:**
- Application crash or overload
- Network issues between Nginx and backend
- Incorrect release deployed

**Operator Actions:**
1. Check which app pool is serving requests:
   ```bash
   docker exec -it nginx tail -n 10 /var/log/nginx/shared_access.log
   ```
2. Identify 5xx errors in logs and correlate with the pool.
3. Check container health and logs:
   ```bash
   docker logs app_blue
   docker logs app_green
   ```
4. Restart failing containers if necessary:
   ```bash
   docker restart app_blue
   ```
5. Verify recovery in watcher logs and Slack (alerts should stop).

---

## ⚙️ Manual Failover Procedure

If needed, manually switch the active pool:

```bash
export ACTIVE_POOL=green
docker compose up -d nginx
```

Validate in logs:
```bash
docker exec -it nginx tail -n 5 /var/log/nginx/shared_access.log
```

Watcher should send a “Failover detected” alert confirming the switch.

---

## 🧩 Additional Notes

- All alerts are sent through Slack using an Incoming Webhook.
- The watcher uses a rolling window of recent requests (default: 20) to calculate error rates.
- Logs are written to `/var/log/nginx/shared_access.log` as structured JSON.

**Example JSON log:**
```json
{
  "time": "2025-11-05T14:32:01+00:00",
  "remote_addr": "172.20.0.1",
  "uri": "/",
  "status": "200",
  "upstream_status": "200",
  "pool": "blue"
}
```

---

## 🧭 Summary Table

| Alert | Description | Immediate Action |
|--------|--------------|------------------|
| Failover Detected | Pool changed | Verify pool health and stability |
| High Error Rate | >50% 5xx responses | Check backend container health |

---

## 🛠️ Escalation
If issues persist or alerts repeat frequently:
1. Notify the on-call DevOps engineer.
2. Share container logs and Slack alert timestamps.
3. Escalate to app team if root cause is application-specific.
