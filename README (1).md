# DisKit: Disk Scheduling Simulator

DisKit is a desktop learning tool that shows how operating-system disk scheduling algorithms order pending read/write requests and how far the disk head travels to serve them. Enter a disk size, a head position and a request queue, pick an algorithm, and DisKit shows the service order, the total head movement and an interactive chart of the head path.

Built by **Group 7**. Repository: <https://github.com/25-01770-del/Disk-Schedulling-Simulator>

## Features

- Three algorithms: **FCFS**, **SSTF** and **SCAN** (with a choice of sweep direction)
- Input validation with clear on-screen error messages
- Three metric cards: total head movement, requests served, average per request
- Step-by-step movement table (`STEP`, `HEAD MOVEMENT`, `DISTANCE`)
- Head-movement chart with hover tooltips and click-to-jump
- Playback controls: previous, next, play/pause, and 1x / 2x / 4x speed
- Random request-queue generator (8 to 12 requests)
- Single file, offline, no database or network access

## Requirements

- Python 3
- Tkinter (included with the standard Python installer for Windows; on some Linux distributions install it separately, e.g. `sudo apt install python3-tk`)

No other packages are needed.

## Running

```bash
python DisKit.py
```

The window opens with default values filled in, FCFS selected and the status pill reading `READY`.

## Using the simulator

1. Choose an algorithm.
2. Fill in the fields (or press **RANDOM** to generate a queue).
3. Click **RUN SIMULATION** or press **Enter**.
4. Read the metric cards, the step table and the chart.
5. Step through the path with the playback controls, a table row, or by clicking a chart point.
6. Click **RESET DEFAULTS** to start over.

### Inputs

| Field | Meaning | Default | Valid values |
|---|---|---|---|
| Algorithm | Scheduling policy | FCFS | FCFS, SSTF, SCAN |
| Initial head position | Cylinder where the head starts | 333 | Whole number, 0 to maximum cylinder |
| Maximum cylinder | Highest cylinder on the disk | 999 | Whole number, at least 1 |
| Request queue | Cylinders to serve, in arrival order | 7, 69, 222, 777, 999, 100, 15, 444, 35, 857, 667 | Comma-separated whole numbers, each 0 to maximum cylinder; duplicates allowed |
| SCAN direction | Initial sweep direction | Toward higher cylinders | Higher / lower (shown only when SCAN is selected) |

### Keyboard shortcuts

| Key | Action |
|---|---|
| Enter | Run the simulation |
| Left / Right | Previous / next step |
| Space | Play / pause |

Left, Right and Space are ignored while the cursor is in an input field.

## Algorithms

- **FCFS (First Come, First Served):** serves requests in arrival order.
- **SSTF (Shortest Seek Time First):** always serves the nearest pending request. If two are equally near, the one earlier in the queue goes first.
- **SCAN (elevator):** sweeps in the chosen direction, serving every request at or beyond the head position, continues to the disk edge (cylinder 0 or the maximum cylinder), reverses, and serves the remaining requests. The edge is added as an extra stop and counts toward total movement, unless the last request in the sweep is already at the edge.

## Reading the output

- **Total head movement:** sum of all head moves from the start through every stop, in cylinders (for SCAN this includes the trip to the edge).
- **Requests served:** number of requests entered. For SCAN the table can have one more row, because the edge stop is not a request.
- **Average per request:** total movement divided by requests served.
- **Status pill:** `READY`, `<ALGORITHM> RUNNING`, `<ALGORITHM> COMPLETE`, or `CHECK INPUTS`.
- **Chart colors:** green line = path traveled, faint line = full path, amber point = current position, cyan point = start, green points = visited, grey points = not yet visited.

## Error messages

| Message | Cause |
|---|---|
| Head position must be a whole number. | Head field is empty or not an integer |
| Maximum cylinder must be a whole number. | Maximum field is empty or not an integer |
| Maximum cylinder must be at least 1. | Maximum is 0 or negative |
| Head position must be between 0 and N. | Head is outside the disk |
| Enter the request queue as comma-separated whole numbers. | Queue contains text or decimals |
| Enter at least one cylinder request. | Queue is empty |
| Every request must be between 0 and N. | A queue value is outside the disk |

## Sample results

With the default inputs (head 333, max 999):

| Algorithm | Total head movement |
|---|---|
| FCFS | 4,152 |
| SSTF | 1,318 |
| SCAN (toward higher) | 1,658 |
| SCAN (toward lower) | 1,332 |

The classic textbook case (SCAN toward higher, head 53, max 199, queue 98, 183, 37, 122, 14, 124, 65, 67) gives a total of 331.

## Project structure

```
DisKit.py    # algorithms, validation, widgets and the Tkinter GUI (single file)
```

Main sections of the file: `fcfs`, `sstf`, `scan` and `calculate_schedule` (algorithms); `InputError` and `_read_inputs` (validation); `GlowButton`, `Segmented` and `Toast` (custom widgets); `DiskSchedulingApp` (interface, playback and chart).

## Team

| Contribution | Member |
|---|---|
| FCFS | Leahne Allen De Guzman |
| SSTF | Kenchi Arasula |
| SCAN | Joseph Akim Salipande |
| Code compilation and GUI development | Ronald Andrei D. Mendoza |
