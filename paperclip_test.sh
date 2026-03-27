#!/bin/bash
# Test script for Paperclip service
set -e

# Perform curl to /tasks endpoint and capture HTTP status code
response=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080/tasks)

if [ "$response" = "200" ]; then
  echo "Test passed: 200 response received"
else
  echo "Test failed: Expected 200, got $response"
  exit 1
fi