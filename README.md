# Backup Manager

A Python-based automated backup system that schedules and performs backups from the command line.

## Components

- `backup_manager.py`: Command-line interface to manage backup schedules and control the background service.
- `backup_service.py`: Background daemon that performs the actual backups by creating compressed `.tar` files.
- `backup_schedules.txt`: Stores the scheduled backups.
- `logs/`: Directory for service and manager log files.
- `backups/`: Directory where the compressed `.tar` files are stored.

## Usage

### Managing Schedules
- **Create a schedule:** `python3 backup_manager.py create "path_to_save;HH:MM;backup_name"`
- **List schedules:** `python3 backup_manager.py list`
- **Delete a schedule:** `python3 backup_manager.py delete [index]`

### Controlling the Service
- **Start service:** `python3 backup_manager.py start`
- **Stop service:** `python3 backup_manager.py stop`

### Viewing Backups
- **List backup files:** `python3 backup_manager.py backups`

## Implementation Details
- Backups are compressed into `.tar` archives using the `tarfile` module.
- Logs include timestamps in `[dd/mm/yyyy hh:mm]` format.
- Errors are handled using `try...except` blocks and logged to the appropriate log files.
- The service runs in the background using `subprocess.Popen` with `start_new_session=True`.
