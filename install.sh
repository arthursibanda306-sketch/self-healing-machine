#!/bin/bash

# Installation script for Self-Healing Machine

echo "Installing Self-Healing Machine..."

# Install dependencies
pip3 install -r requirements.txt

# Create systemd service
SERVICE_FILE="/etc/systemd/system/self-healing.service"
cat > $SERVICE_FILE << EOF
[Unit]
Description=Self-Healing Machine
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/path/to/self-healing-machine
ExecStart=/usr/bin/python3 main.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd and enable service
systemctl daemon-reload
systemctl enable self-healing.service
systemctl start self-healing.service

echo "Installation complete. Service started."
