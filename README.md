# YOLO Labeler

A robust, modular, PyQt6-based bounding-box annotation tool specifically designed for the YOLOv5 format.

## Features

- **Native PyQt6 Interface**: A clean, responsive UI with a central graphics view, a side panel for seamless image and object navigation, and a functional toolbar.
- **YOLOv5 Format Support**: Natively parses and saves normalized coordinates (`.txt` files) alongside your image datasets. Supports automatic discovery of `.classes.txt`.
- **Edit & View Modes**: Safely review labels without accidentally modifying them in View Mode, and seamlessly switch to Edit mode to annotate.
- **Intuitive Bounding Box Manipulation**: Context-aware cursor changing helps seamlessly draw, move, and dynamically resize existing objects based on the edge or corner you hover over.
- **Smart Assignment Dialog**: Easily swap and assign object classes using an improved Object ID assignment dialogue with auto-coloring.
- **Auto-Save Functionality**: Save your progress automatically as you navigate through dataset frames, configurable via the toolbar.
- **Auto-Deselect**: Automatically clears selections to optimize repetitive bounding-box drawing.

## Prerequisites

- Python 3.11+
- UNIX-like OS or MacOS (for `Makefile` support)

## Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/vudaoanhtuan/yolo-labeler.git
   cd yolo-labeler
   ```

2. **Setup the environment:**
   We provide a handy `Makefile` that will automatically create a `.venv` virtual environment and install all necessary dependencies (including PyQt6).
   ```bash
   make setup
   ```

## Usage

1. **Run the Application:**
   ```bash
   make run
   ```
2. **Open a Dataset Directory:**
   - Click `Open` (or press `Cmd/Ctrl+O`).
   - Select a folder containing your images. The application expects (or will create) YOLOv5-style label files. A generic `classes.txt` can also be provided or updated within the directory constraints.
3. **Annotate!**
   - Toggle into **Edit Mode** if not already in it.
   - Use the **Add button** or press `A` to start drawing a bbox.
   - You can quickly navigate back and forth using the Left and Right arrows to evaluate and label different frames.
   - Select boxes in the canvas or side panel to move them, click their edges to resize, or swap their class.

## Keyboard Shortcuts

| Action | Shortcut |
| ------ | -------- |
| **Open Directory** | `Cmd+O` / `Ctrl+O` |
| **Toggle Edit/View Mode** | `M` |
| **Previous Image** | `Left Arrow` |
| **Next Image** | `Right Arrow` |
| **Zoom In** | `Cmd/Ctrl +` |
| **Zoom Out** | `Cmd/Ctrl -` |
| **Draw Box (Add)** | `A` |
| **Exit Draw Mode** | `Escape` |
| **Delete Selected Box** | `Backspace` or `Delete` |

## Development Tasks

Other available Make tasks:
- `make lint` - Runs `ruff` checks over the codebase to enforce code style.
- `make clean` - Deletes the `.venv` directory and `.pycache` files.
