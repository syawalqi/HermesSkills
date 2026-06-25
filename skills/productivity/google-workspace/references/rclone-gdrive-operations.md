# rclone GDrive Operations

rclone is an alternative to gws CLI for Google Drive file operations. Useful for bulk transfers, sync, and when gws isn't set up.

## Remote Configuration

```bash
rclone listremotes                    # List configured remotes
rclone config show gdrive:            # Show remote config
rclone about gdrive:                  # Show storage usage
```

## Basic Operations

```bash
# List files
rclone ls gdrive:path/to/folder/
rclone lsd gdrive:path/               # List directories only

# Copy (local → remote, remote → local, remote → remote)
rclone copy /local/file gdrive:path/
rclone copy gdrive:path/file /local/
rclone copy gdrive:src/ gdrive:dst/   # Server-side copy

# Delete
rclone delete gdrive:path/to/file
rclone purge gdrive:path/to/folder/   # Delete folder and contents

# Move (copy + delete)
rclone move /local/file gdrive:path/
```

## Known Quirks

### Cannot delete user-uploaded files
rclone returns `403: The user does not have sufficient permissions for this file` when trying to delete files that were uploaded directly via the Google Drive web UI (not through rclone). This is a Google API permission scoping issue.

**Workaround:** Ask the user to delete manually, or ensure files are uploaded via rclone in the first place.

### Cannot rclone move/copy individual files as source path
`rclone copy gdrive:path/file.txt gdrive:dst/` treats the source as a directory root and fails with "directory not found".

**Workaround:** For individual files, use absolute local paths:
```bash
rclone copy /local/path/file.txt gdrive:dst/
```
Or copy the entire directory:
```bash
rclone copy gdrive:src-dir/ gdrive:dst-dir/ --include "file.txt"
```

### Timeouts on large files
Large files (>1MB) may timeout with default settings. Increase timeout:
```bash
rclone copy gdrive:path/large.pdf /local/ --timeout 60s
```

### Case sensitivity
Google Drive is case-insensitive in the web UI, but rclone may treat `Metopen/` and `metopen/` as different folders. Consolidate to one case.

## Server-Side Moves (no download)

When both source and destination are on the same remote, rclone performs server-side operations (fast, no bandwidth used):
```bash
rclone move gdrive:old-path/ gdrive:new-path/
rclone copy gdrive:src/ gdrive:dst/
```

## Useful Flags

- `--dry-run` — Preview changes without executing
- `--progress` — Show transfer progress
- `--verbose` / `-v` — Detailed logging
- `--timeout DURATION` — Per-operation timeout (default 5m)
- `--retries 3` — Retry on transient errors
- `--stats-one-line` — Compact progress display
