#!/bin/bash

# Default values
PORT=""
LOGLEVEL="DEBUG"
NAME=""

# Usage function
usage() {
    echo "Usage: $0 <name> [port] [loglevel]"
    echo "  name: matches name with program prefix in src/mcp (e.g., 'smard' for 'smard_mcp_server.py')"
    echo "  port: optional port number"
    echo "  loglevel: optional log level (default: DEBUG)"
    exit 1
}

if [ $# -lt 1 ]; then
    usage
fi

NAME=$1
[ -n "$2" ] && PORT=$2
[ -n "$3" ] && LOGLEVEL=$3

SCRIPT_PATH="src/mcp/${NAME}_mcp_server.py"

if [ ! -f "$SCRIPT_PATH" ]; then
    echo "Error: Script $SCRIPT_PATH not found."
    exit 1
fi

export PYTHONPATH=$PYTHONPATH:.

CMD="python3 $SCRIPT_PATH --log-level $LOGLEVEL"
if [ -n "$PORT" ]; then
    CMD="$CMD --port $PORT"
fi

echo "Running: $CMD"
$CMD
