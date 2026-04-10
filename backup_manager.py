import os
import sys
import subprocess
import signal
import logging
import argparse
from pathlib import Path

# Constants for project paths
LOGS_DIR = Path("logs")
LOG_FILE = LOGS_DIR / "backup_manager.log"
SCHEDULES_FILE = Path("backup_schedules.txt")
BACKUPS_DIR = Path("backups")
PID_FILE = Path("backup_service.pid")

# Ensure directories exist
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Configure logging with the exact required format
logger = logging.getLogger("backup_manager")
logger.setLevel(logging.INFO)
handler = logging.FileHandler(str(LOG_FILE))
formatter = logging.Formatter('[%(asctime)s] %(message)s', datefmt='%d/%m/%Y %H:%M')
handler.setFormatter(formatter)
logger.addHandler(handler)

def create_schedule(schedule_str):
    """Validates and adds a new schedule to backup_schedules.txt."""
    try:
        parts = schedule_str.split(';')
        if len(parts) != 3 or any(not p for p in parts):
            logger.info(f"Error: malformed schedule: {schedule_str}")
            return
        
        with SCHEDULES_FILE.open("a") as f:
            f.write(f"{schedule_str}\n")
        logger.info(f"New schedule added: {schedule_str}")
    except Exception as e:
        logger.error(f"Error creating schedule: {e}")

def list_schedules():
    """Prints and logs the scheduled backups."""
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
    """Deletes a schedule at the given index."""
    if not SCHEDULES_FILE.exists():
        logger.info("Error: can't find backup_schedules.txt")
        return

    try:
        lines = SCHEDULES_FILE.read_text().splitlines()
        if not (0 <= index < len(lines)):
            logger.info(f"Error: can't find schedule at index {index}")
            return

        del lines[index]
        SCHEDULES_FILE.write_text("\n".join(lines) + ("\n" if lines else ""))
        logger.info(f"Schedule at index {index} deleted")
    except Exception as e:
        logger.error(f"Error deleting schedule: {e}")

def list_backups():
    """Lists files in the backups directory."""
    if not BACKUPS_DIR.exists():
        logger.info("Error: can't find backups directory")
        return

    try:
        logger.info("Show backups list")
        for file in sorted(BACKUPS_DIR.glob("*.tar")):
            print(file.name)
    except Exception as e:
        logger.error(f"Error listing backups: {e}")

def start_service():
    """Starts the backup service in the background."""
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            os.kill(pid, 0)
            logger.info("Error: backup_service already running")
            return
        except (OSError, ValueError):
            PID_FILE.unlink()

    try:
        process = subprocess.Popen([sys.executable, "backup_service.py"], 
                                  start_new_session=True, 
                                  stdout=subprocess.DEVNULL, 
                                  stderr=subprocess.DEVNULL)
        PID_FILE.write_text(str(process.pid))
        logger.info("backup_service started")
    except Exception as e:
        logger.error(f"Error: can't start backup_service: {e}")

def stop_service():
    """Stops the backup service background process."""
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

def main():
    parser = argparse.ArgumentParser(description="Backup Manager CLI", add_help=False)
    subparsers = parser.add_subparsers(dest="command")

    # Command: create
    create_parser = subparsers.add_parser("create")
    create_parser.add_argument("schedule", nargs="?")

    # Command: list
    subparsers.add_parser("list")

    # Command: delete
    delete_parser = subparsers.add_parser("delete")
    delete_parser.add_argument("index", type=int, nargs="?")

    # Command: start
    subparsers.add_parser("start")

    # Command: stop
    subparsers.add_parser("stop")

    # Command: backups
    subparsers.add_parser("backups")

    # We need to parse manually to handle missing args without default error prints
    # as the instructions expect specific log entries.
    args = parser.parse_args()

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
    elif args.command:
        # argparse handles this generally, but if it doesn't match a subcommand:
        logger.info(f"Error: unknown command '{args.command}'")
    else:
        # No command provided, check sys.argv directly for unknown commands
        if len(sys.argv) > 1:
            logger.info(f"Error: unknown command '{sys.argv[1]}'")

if __name__ == "__main__":
    main()
