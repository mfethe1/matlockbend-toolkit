#!/bin/bash
openclaw cron list | grep error && echo "Cron errors found!" || echo "All crons healthy"
curl -s https://api-production-86f5.up.railway.app/ready | grep healthy && echo "API healthy" || echo "API issues"
grep -c "API rate limit reached" ~/.openclaw/logs/gateway.err.log | awk '{if ($1 > 10) print "ALERT: High rate limit failures: "$1" occurrences."}'
