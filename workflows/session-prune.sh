#!/usr/bin/env bash
# Cron job: prune Hermes sessions older than 90 days
exec hermes sessions prune --older-than 90 --yes
