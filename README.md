# Backup Manager

**A lightweight local backup scheduler written in Python, using only the standard library.**

Backup Manager separates the command-line interface from a background polling service. It provides hands-on examples of process lifecycle management, file-based scheduling, archive creation and logging.

## Features

- Create, list and delete one-time backup schedules.
- Start and stop the background process from the command line.
- Archive files or directories into local TAR files.
- Manage schedules and process state with plain-text files.
- Record timestamped actions and errors in separate service and manager logs.

## Quick start

Requires Python 3 and a Unix-like environment with process signals. Run all commands from the repository root:

```bash
git clone https://github.com/oldvibe/backup_manager.git
cd backup_manager
```

Choose a directory you own and a future local time in 24-hour format. Use a unique archive name without path separators.

```bash
python3 backup_manager.py create "/path/to/sample-folder;18:30;sample-backup"
python3 backup_manager.py list
python3 backup_manager.py start
```

After the scheduled time, review the backup and service log:

```bash
python3 backup_manager.py backups
tar -tf backups/sample-backup.tar
cat logs/backup_service.log
python3 backup_manager.py stop
```

## Command reference

| Command | Behavior |
| --- | --- |
| `create "path;HH:MM;name"` | Append a schedule to the local schedule file |
| `list` | Print schedules with zero-based indexes |
| `delete INDEX` | Remove the selected schedule |
| `start` | Start the background service and save its process ID |
| `stop` | Send SIGTERM to the stored process ID |
| `backups` | List local TAR files |

Prefix each command with `python3 backup_manager.py`.

## Architecture

~~~mermaid
flowchart LR
  CLI[backup_manager.py] --> S[backup_schedules.txt]
  CLI --> P[backup_service.pid]
  CLI --> B[backup_service.py]
  S --> B
  B --> T[backups/*.tar]
  CLI --> L[Manager log]
  B --> M[Service log]
~~~

The service checks local system time every 45 seconds. A matching schedule triggers archive creation and removal of the schedule entry. Archives store the source basename rather than the full absolute source path. Runtime state is generated locally, not committed.

| File | Responsibility |
| --- | --- |
| [backup_manager.py](backup_manager.py) | CLI parsing, schedule management, process control |
| [backup_service.py](backup_service.py) | Time matching, archiving, polling and logging |
| [EXPLANATION.md](EXPLANATION.md) | Additional implementation notes |

## Operational limitations

This is an educational backup utility, not a production disaster-recovery system. It creates uncompressed TAR archives, not encrypted or incremental backups. Identical names can overwrite previous archives. Schedules are one-shot, and the implementation removes a due entry even if archive creation reports failure. The local-time poller does not catch up missed schedules; schedule updates are not synchronized across processes. PID-file reuse and user-controlled paths also require caution.

Use a test directory and inspect archives before trusting them with important files. No automated test suite or built-in restore command is included.
