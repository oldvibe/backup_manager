import os
import time
import tarfile
import logging
from datetime import datetime
from pathlib import Path

# --- Configuration & Paths ---
LOGS_DIR = Path("logs")
LOG_FILE = LOGS_DIR / "backup_service.log"
SCHEDULES_FILE = Path("backup_schedules.txt")
BACKUPS_DIR = Path("backups")

def setup_logger():
    """
    Configures and returns the logger for the backup service.
    Format: [dd/mm/yyyy hh:mm] message
    """
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("backup_service")
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:
        handler = logging.FileHandler(str(LOG_FILE))
        # Custom formatter for the bracketed timestamp
        formatter = logging.Formatter('[%(asctime)s] %(message)s', datefmt='%d/%m/%Y %H:%M')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

logger = setup_logger()

# --- Backup Logic ---

def execute_backup(source_path_str, backup_name):
    """
    Compresses the target directory/file into a .tar archive.
    Saves the result in the backups directory.
    """
    try:
        source_path = Path(source_path_str)
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        backup_file = BACKUPS_DIR / f"{backup_name}.tar"
        
        with tarfile.open(str(backup_file), "w") as tar:
            # arcname ensures we don't store the full absolute path in the archive
            tar.add(str(source_path), arcname=source_path.name)
        
        logger.info(f"Backup done for {source_path_str} in {backup_file}")
        return True
    except Exception as e:
        logger.error(f"Error performing backup for {source_path_str}: {e}")
        return False

def process_schedules():
    """
    Reads the schedules file, executes due backups, and removes them from the file.
    A backup is due if the scheduled time matches the current system time (HH:MM).
    """
    if not SCHEDULES_FILE.exists():
        return

    try:
        lines = SCHEDULES_FILE.read_text().splitlines()
        if not lines:
            return

        current_time_str = datetime.now().strftime("%H:%M")
        remaining_schedules = []
        file_needs_update = False

        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            try:
                parts = line.split(';')
                if len(parts) == 3:
                    path, scheduled_time, name = parts
                    # Check if the current time matches the schedule
                    if scheduled_time == current_time_str:
                        execute_backup(path, name)
                        file_needs_update = True
                        # By not adding to remaining_schedules, we "remove" it
                    else:
                        remaining_schedules.append(line)
                else:
                    # Keep malformed lines to avoid accidental data loss
                    remaining_schedules.append(line)
            except Exception as e:
                logger.error(f"Error parsing schedule line '{line}': {e}")
                remaining_schedules.append(line)

        # Only rewrite the file if a schedule was processed
        if file_needs_update:
            content = "\n".join(remaining_schedules)
            if remaining_schedules:
                content += "\n"
            SCHEDULES_FILE.write_text(content)
            
    except Exception as e:
        logger.error(f"Error processing schedules: {e}")

# --- Main Service Loop ---

def main():
    """
    The main service entry point. Runs in an infinite loop,
    checking for due backups every 45 seconds.
    """
    logger.info("Backup service started")
    while True:
        try:
            process_schedules()
            # Sleep to save CPU cycles; 45 seconds ensures we don't miss or double-trigger a minute
            time.sleep(45)
        except Exception as e:
            logger.error(f"Critical error in service loop: {e}")
            time.sleep(45)

if __name__ == "__main__":
    main()
