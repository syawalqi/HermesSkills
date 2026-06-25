# rclone Google Drive Delivery

When the user has `rclone` installed with a `gdrive:` remote configured, use this
for delivering multi-file deliverables instead of MEDIA file attachments.

## Prerequisite

```bash
# Check if rclone is available and gdrive: remote exists
which rclone                              # should show path
rclone listremotes | grep drive           # should show 'gdrive:'
```

If no `gdrive:` remote, fall back to MEDIA file delivery.

## Workflow

### 1. Create the folder structure

```bash
# Single topic
rclone mkdir gdrive:Topic-Name

# With parent category for organization (preferred)
rclone mkdir gdrive:research-study
```

### 2. Upload the files

```bash
# Copy all chapter files
rclone copy /path/to/project/ gdrive:research-study/Topic-Name/ -v
```

### 3. Retrieve the folder ID for sharing

```bash
rclone lsjson gdrive: --dirs-only | python3 -c "
import json, sys
data = json.load(sys.stdin)
for item in data:
    if item['Name'] == 'research-study':
        print(f'ID={item[\"ID\"]}')"
```

### 4. Send the link

Construct the Drive URL: `https://drive.google.com/drive/folders/{ID}`

## Example

```bash
# Create parent + topic folder
rclone mkdir gdrive:research-study
rclone mkdir gdrive:research-study/Python-Literature

# Upload 10 chapter files
rclone copy /root/python-literature/ gdrive:research-study/Python-Literature/ -v

# Get folder ID
rclone lsjson gdrive: --dirs-only | python3 -c "..."
# → Send https://drive.google.com/drive/folders/1h85OU42fV3DgqxDhZ5033KpGM6T7uawK
```

## Notes

- rclone server-side moves (`rclone move`) are instant for Google Drive — use
  them if the user wants to reorganize after initial upload.
- The `-v` flag gives per-file progress; omit for quiet operation.
- Google Drive API quotas apply (~10 req/s per user). Batch uploads of 10+
  files should use `rclone copy` (parallel by default) rather than individual
  `rclone backend` calls.
