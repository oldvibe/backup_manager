import os
import sys
import subprocess
import signal
import logging
import argparse
from pathlib import Path

# --- Configuration & Paths ---
LOGS_DIR = Path("logs")
LOG_FILE = LOGS_DIR / "backup_manager.log"
SCHEDULES_FILE = Path("backup_schedules.txt")
BACKUPS_DIR = Path("backups")
PID_FILE = Path("backup_service.pid")

def setup_logger():
    """
    Configures and returns the logger for the backup manager.
    Format: [dd/mm/yyyy hh:mm] message
    """
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("backup_manager")
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:
        handler = logging.FileHandler(str(LOG_FILE))
        # Custom formatter for the bracketed timestamp as per requirements
        formatter = logging.Formatter('[%(asctime)s] %(message)s', datefmt='%d/%m/%Y %H:%M')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

logger = setup_logger()

# --- Schedule Management ---

def create_schedule(schedule_str):
    """
    Validates and adds a new backup schedule to the schedules file.
    Expects format: "path_to_save;HH:MM;backup_name"
    """
    try:
        parts = schedule_str.split(';')
        # Basic validation for the 3 required fields
        if len(parts) != 3 or any(not p.strip() for p in parts):
            logger.info(f"Error: malformed schedule: {schedule_str}")
            return
        
        with SCHEDULES_FILE.open("a") as f:
            f.write(f"{schedule_str}\n")
        logger.info(f"New schedule added: {schedule_str}")
    except Exception as e:
        logger.error(f"Error creating schedule: {e}")

def list_schedules():
    """
    Reads the schedules file and prints each entry with its index.
    Logs the action or an error if the file is missing.
    """
    if not SCHEDULES_FILE.exists():
        logger.info("Error: can't find backup_schedules.txt")
        return

    try:
        logger.info("Show schedules list")
        lines = SCHEDULES_FILE.read_text().splitlines()
        for i, line in enumerate(lines):
            print(f"{i}: {line}")
    except Exception as e:
        logger.error(f"Error listing schedules: {e}")

def delete_schedule(index):
    """
    Deletes the schedule at the specified index from the schedules file.
    Logs the action or an error if the index or file is missing.
    """
    if not SCHEDULES_FILE.exists():
        logger.info("Error: can't find backup_schedules.txt")
        return

    try:
        lines = SCHEDULES_FILE.read_text().splitlines()
        if not (0 <= index < len(lines)):
            logger.info(f"Error: can't find schedule at index {index}")
            return

        deleted_line = lines.pop(index)
        # Rewrite the file with remaining schedules
        SCHEDULES_FILE.write_text("\n".join(lines) + ("\n" if lines else ""))
        logger.info(f"Schedule at index {index} deleted")
    except Exception as e:
        logger.error(f"Error deleting schedule: {e}")

def list_backups():
    """
    Lists all compressed .tar files currently in the backups directory.
    Logs the action or an error if the directory is missing.
    """
    if not BACKUPS_DIR.exists():
        logger.info("Error: can't find backups directory")
        return

    try:
        logger.info("Show backups list")
        # List only .tar files and sort them for clarity
        for file in sorted(BACKUPS_DIR.glob("*.tar")):
            print(file.name)
    except Exception as e:
        logger.error(f"Error listing backups: {e}")

# --- Service Control ---

def start_service():
    """
    Launches the backup_service.py as a background process.
    Checks if it's already running via the PID file.
    """
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            os.kill(pid, 0)  # Signal 0 checks if the process is alive
            logger.info("Error: backup_service already running")
            return
        except (OSError, ValueError):
            # Process not running or stale PID file, safe to remove
            PID_FILE.unlink()

    try:
        # start_new_session=True makes it run independently of the parent terminal
        process = subprocess.Popen(
            [sys.executable, "backup_service.py"],
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        PID_FILE.write_text(str(process.pid))
        logger.info("backup_service started")
    except Exception as e:
        logger.error(f"Error: can't start backup_service: {e}")

def stop_service():
    """
    Terminates the backup_service.py process using the PID stored in the PID file.
    Logs an error if the service isn't running or can't be stopped.
    """
    if not PID_FILE.exists():
        logger.info("Error: can't stop backup_service")
        return

    try:
        pid = int(PID_FILE.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        PID_FILE.unlink()
        logger.info("backup_service stopped")
    except Exception:
        logger.info("Error: can't stop backup_service")

# --- Main Entry Point ---

def main():
    """
    Parses command-line arguments and routes to the appropriate task function.
    Handles 'create', 'list', 'delete', 'start', 'stop', and 'backups' commands.
    """
    parser = argparse.ArgumentParser(description="Backup Manager CLI", add_help=False)
    subparsers = parser.add_subparsers(dest="command")

    # Command definitions
    subparsers.add_parser("create").add_argument("schedule", nargs="?")
    subparsers.add_parser("list")
    subparsers.add_parser("delete").add_argument("index", type=int, nargs="?")
    subparsers.add_parser("start")
    subparsers.add_parser("stop")
    subparsers.add_parser("backups")

    args = parser.parse_args()

    # Routing logic with specific error logging for missing arguments
    if args.command == "create":
        if args.schedule:
            create_schedule(args.schedule)
        else:
            logger.info("Error: missing schedule for create command")
    elif args.command == "list":
        list_schedules()
    elif args.command == "delete":
        if args.index is not None:
            delete_schedule(args.index)
        else:
            logger.info("Error: missing index for delete command")
    elif args.command == "start":
        start_service()
    elif args.command == "stop":
        stop_service()
    elif args.command == "backups":
        list_backups()
    else:
        # Handle unknown commands or missing command
        cmd = sys.argv[1] if len(sys.argv) > 1 else None
        if cmd:
            logger.info(f"Error: unknown command '{cmd}'")

if __name__ == "__main__":
    main()
