#!/usr/bin/env bash
# Use the same validated configuration for setup and reconfiguration.
exec bash "$(dirname "$0")/setup_turn_server.sh"
