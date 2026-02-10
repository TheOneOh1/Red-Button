#!/bin/bash
# =============================================================
# start_all.sh — Compile and start all mock Java services
# Each service runs as a background process.
# =============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "[ISCD Test] Compiling MockService.java..."
javac MockService.java
echo "[ISCD Test] Compilation successful."
echo

echo "[ISCD Test] Starting mock services..."
echo

declare -A SERVICES=(
    ["user-service"]=9001
    ["order-service"]=9002
    ["payment-service"]=9003
    ["notification-service"]=9004
    ["inventory-service"]=9005
)

PIDS=()

for name in "${!SERVICES[@]}"; do
    port=${SERVICES[$name]}
    java MockService "$port" "$name" &
    PIDS+=($!)
    echo "[ISCD Test] Started $name on port $port (PID: $!)"
    sleep 0.5
done

echo
echo "[ISCD Test] All ${#SERVICES[@]} mock services started!"
echo "[ISCD Test] PIDs: ${PIDS[*]}"
echo
echo "[ISCD Test] Press Ctrl+C to stop all services."

# Trap SIGINT/SIGTERM to kill all child processes
trap 'echo; echo "[ISCD Test] Stopping all services..."; kill "${PIDS[@]}" 2>/dev/null; wait; echo "[ISCD Test] All stopped."' SIGINT SIGTERM

# Wait for all background processes
wait
