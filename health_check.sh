#!/bin/bash
openclaw cron list | grep error && echo "Cron errors found!" || echo "All crons healthy"
curl -s https://api-production-86f5.up.railway.app/ready | grep healthy && echo "API healthy" || echo "API issues"
