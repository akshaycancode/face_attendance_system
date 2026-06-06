"""
kiosk/boot_manager.py
======================
Generates autostart scripts for Raspberry Pi deployment.
Provides systemd service file generation and install/uninstall helpers.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import BASE_DIR
from logger_config import get_runtime_logger

logger = get_runtime_logger()

SERVICE_NAME = "face-attendance"
SERVICE_DESCRIPTION = "Face Recognition Attendance System"

SYSTEMD_TEMPLATE = """[Unit]
Description={description}
After=multi-user.target
Wants=graphical.target

[Service]
Type=simple
User={user}
WorkingDirectory={workdir}
ExecStart={python} {app_path} --kiosk --mode auto
Restart=always
RestartSec=10
Environment=DISPLAY=:0
StandardOutput=append:{log_path}/kiosk_stdout.log
StandardError=append:{log_path}/kiosk_stderr.log

[Install]
WantedBy=multi-user.target
"""

AUTOSTART_TEMPLATE = """[Desktop Entry]
Type=Application
Name={description}
Exec={python} {app_path} --kiosk --mode auto
X-GNOME-Autostart-enabled=true
"""


def generate_systemd_service(user: str = None) -> str:
    """
    Generate a systemd service file content.

    Parameters
    ----------
    user : str
        Linux username to run the service as.

    Returns
    -------
    str
        The service file content.
    """
    import getpass
    if user is None:
        try:
            user = getpass.getuser()
        except Exception:
            user = "pi"

    app_path = os.path.join(BASE_DIR, "app.py")
    log_path = os.path.join(BASE_DIR, "logs")

    # Try to find the venv python
    venv_python = os.path.join(BASE_DIR, "venv", "bin", "python")
    if not os.path.exists(venv_python):
        venv_python = sys.executable

    content = SYSTEMD_TEMPLATE.format(
        description=SERVICE_DESCRIPTION,
        user=user,
        workdir=BASE_DIR,
        python=venv_python,
        app_path=app_path,
        log_path=log_path,
    )
    return content


def save_systemd_service(output_path: str = None, user: str = None) -> str:
    """
    Generate and save the systemd service file.

    Returns
    -------
    str
        Path to the saved file.
    """
    if output_path is None:
        output_path = os.path.join(BASE_DIR, f"{SERVICE_NAME}.service")

    content = generate_systemd_service(user)
    with open(output_path, "w") as f:
        f.write(content)

    logger.info("Systemd service file saved: %s", output_path)
    return output_path


def print_install_instructions() -> None:
    """Print instructions for installing the systemd service."""
    service_path = os.path.join(BASE_DIR, f"{SERVICE_NAME}.service")
    print(f"""
  ─── Raspberry Pi Autostart Setup ───

  1. Generate the service file:
     python app.py --generate-service

  2. Copy to systemd:
     sudo cp {service_path} /etc/systemd/system/{SERVICE_NAME}.service

  3. Enable and start:
     sudo systemctl daemon-reload
     sudo systemctl enable {SERVICE_NAME}
     sudo systemctl start {SERVICE_NAME}

  4. Check status:
     sudo systemctl status {SERVICE_NAME}

  5. View logs:
     journalctl -u {SERVICE_NAME} -f

  6. To stop:
     sudo systemctl stop {SERVICE_NAME}

  7. To disable autostart:
     sudo systemctl disable {SERVICE_NAME}
""")


def generate_desktop_autostart() -> str:
    """Generate a .desktop autostart entry for LXDE/Wayland."""
    app_path = os.path.join(BASE_DIR, "app.py")
    venv_python = os.path.join(BASE_DIR, "venv", "bin", "python")
    if not os.path.exists(venv_python):
        venv_python = sys.executable

    return AUTOSTART_TEMPLATE.format(
        description=SERVICE_DESCRIPTION,
        python=venv_python,
        app_path=app_path,
    )
