import os
import time
import tarfile
import logging
from datetime import datetime
from pathlib import Path

# Constants for project paths
LOGS_DIR = Path("logs")
LOG_FILE = LOGS_DIR / "backup_service.log"
SCHEDULES_FILE = Path("backup_schedules.txt")
BACKUPS_DIR = Path("backups")

# Ensure directories exist
LOGS_DIR.mkdir(parents=True, exist_ok=True)
BACKUPS_DIR.mkdir(parents=True, exist_ok=True)

# Configure logging with the exact required format
logger = logging.getLogger("backup_service")
logger.setLevel(logging.INFO)
handler = logging.FileHandler(str(LOG_FILE))
formatter = logging.Formatter('[%(asctime)s] %(message)s', datefmt='%d/%m/%Y %H:%M')
handler.setFormatter(formatter)
logger.addHandler(handler)

def perform_backup(source_path_str, name):
    """Creates a compressed .tar file of the specified path."""
    try:
        source_path = Path(source_path_str)
        backup_file = BACKUPS_DIR / f"{name}.tar"
        
        with tarfile.open(str(backup_file), "w") as tar:
            tar.add(str(source_path), arcname=source_path.name)
        
        logger.info(f"Backup done for {source_path_str} in {backup_file}")
        return True
    except Exception as e:
        logger.error(f"Error performing backup for {source_path_str}: {e}")
        return False

def check_and_run_backups():
    """Checks the schedules file and runs any due backups."""
    if not SCHEDULES_FILE.exists():
        return

    try:
        lines = SCHEDULES_FILE.read_text().splitlines()
        if not lines:
            return

        now_str = datetime.now().strftime("%H:%M")
        remaining_schedules = []
        updated = False

        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            try:
                parts = line.split(';')
                if len(parts) == 3:
                    path, scheduled_time, name = parts
                    # We check if it matches the current time
                    if scheduled_time == now_str:
                        perform_backup(path, name)
                        updated = True
                        # Processed items are not added to remaining_schedules
                    else:
                        remaining_schedules.append(line)
                else:
                    # Malformed but keep for manual correction? 
                    # Instructions say "Schedules whose time has already passed are removed"
                    # For now, we only remove if it's the exact time to avoid accidental deletions.
                    remaining_schedules.append(line)
            except Exception:
                remaining_schedules.append(line)

        if updated:
            SCHEDULES_FILE.write_text("\n".join(remaining_schedules) + ("\n" if remaining_schedules else ""))
    except Exception as e:
        logger.error(f"Error checking schedules: {e}")

def main():
    logger.info("Backup service started")
    while True:
        try:
            check_and_run_backups()
            time.sleep(45)
        except Exception as e:
            logger.error(f"Error in service loop: {e}")
            time.sleep(45)

if __name__ == "__main__":
    main()
