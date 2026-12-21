#!/bin/bash
set -e

echo "Starting RPiCar Service"

sudo cp service/rpicar.service /etc/systemd/system/

sudo systemctl daemon-reload
sudo systemctl enable rpicar

echo "Done"