[Unit]
Description=mw-panel daemon
After=network.target

[Service]
Type=simple
WorkingDirectory={$SERVER_PATH}/web
Environment=PATH={$SERVER_PATH}/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
Environment=VIRTUAL_ENV={$SERVER_PATH}
ExecStart={$SERVER_PATH}/bin/gunicorn -c setting.py app:app
ExecStop=/bin/kill -TERM $MAINPID
ExecReload=/bin/kill -HUP $MAINPID
KillMode=process
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
