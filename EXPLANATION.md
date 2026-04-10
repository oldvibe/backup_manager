# Backup Manager - Technical Documentation & Concepts

This document provides a deep dive into the architecture, implementation details, and core concepts used in the Backup Manager project.

---

## 1. Project Structure

- **`backup_manager.py`**: The "Command Center" (CLI). It doesn't perform backups itself but manages the configuration (`backup_schedules.txt`) and controls the lifecycle of the service.
- **`backup_service.py`**: The "Worker" (Daemon). It runs silently in the background, monitors the clock, and executes the actual file compression.
- **`backup_schedules.txt`**: The "Source of Truth". A simple flat-file database where each line represents a task: `path;time;name`.
- **`logs/`**: The "Audit Trail". Contains separate logs for the manager and the service to allow for isolated debugging.
- **`backups/`**: The "Vault". Stores the resulting `.tar` archives.
- **`backup_service.pid`**: The "Lock File". Stores the Process ID of the running service to prevent multiple instances and allow the manager to stop it.

---

## 2. Core Concepts "Under the Hood"

### A. Daemonization (Background Processes)
A "daemon" is a computer program that runs as a background process, rather than being under the direct control of an interactive user.
- **Implementation**: We use `subprocess.Popen` with `start_new_session=True`. This "detaches" the `backup_service.py` from the `backup_manager.py` terminal. If you close your terminal, the service keeps running.
- **Management**: Since the service is detached, we save its **PID (Process ID)** to a file. This is a standard industry practice. To stop the service, the manager reads the PID and sends a `SIGTERM` (Signal Terminate) using `os.kill(pid, signal.SIGTERM)`.

### B. Polling Mechanism
The service uses a **polling** strategy. Instead of the OS telling the script "it's time," the script asks the OS "what time is it?" every 45 seconds.
- **Why 45 seconds?**: We want to check frequently enough that we don't miss a specific minute (like 14:02), but not so frequently that we waste CPU power. A 45-second sleep ensures we hit every minute at least once but never more than twice (and our logic prevents double-triggering by removing the schedule after the first hit).

### C. Atomic-like File Updates
When the service finishes a backup, it needs to remove that line from `backup_schedules.txt`.
- **Logic**: It reads the *entire* file into memory, filters out the processed line, and writes the *entire* remaining content back. For small schedule files, this is fast and prevents the file from becoming corrupted compared to trying to delete a line in the middle of a live file stream.

---

## 3. Library Breakdown (Why we used them)

### `pathlib` (Object-Oriented Paths)
Instead of treating paths as "strings" (which leads to errors with slashes `/` vs `\`), we treat them as **Objects**.
- **Benefit**: `Path("logs") / "file.log"` automatically handles platform differences. `path.exists()` and `path.read_text()` make the code much more readable than the older `os.path` functions.

### `argparse` (CLI Routing)
Parsing `sys.argv` manually is error-prone. `argparse` creates a structured tree of commands.
- **Benefit**: It handles sub-commands (`create`, `delete`) and types (converting the index string to an `int`) automatically, allowing us to focus on the logic instead of string slicing.

### `logging` (Structured Event Tracking)
Using `print()` for logs is bad practice because you can't easily turn it off or redirect it.
- **Benefit**: The `logging` module allows us to set a **Formatter**. We used `datefmt='%d/%m/%Y %H:%M'` to strictly match the project requirement. It handles opening and closing file streams safely.

### `tarfile` (Archiving & Compression)
The `.tar` format (Tape Archive) collects multiple files into one.
- **Logic**: We use `tar.add(source, arcname=name)`. The `arcname` parameter is crucial—it ensures that when you extract the backup, you get a clean folder instead of a massive nested path like `home/user/project/test_dir`.

---

## 4. Error Handling Strategy

We use **Defensive Programming** with `try...except` blocks around every "danger zone":
1. **File I/O**: If the schedule file is deleted while the script is running, the `try` block catches it and logs a clean error instead of crashing.
2. **Process Management**: If you try to stop a service that was already killed manually, `os.kill` will raise an error. Our `try` block catches this and tells the user "can't stop backup_service" gracefully.
3. **Parsing**: If a user manually edits `backup_schedules.txt` and makes a mistake, the service's parsing `try` block will skip that line and log the error rather than stopping all other backups.
