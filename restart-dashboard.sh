#!/bin/sh
set -eu

sudo systemctl restart nekopi-dashboard.service
systemctl is-active nekopi-dashboard.service
