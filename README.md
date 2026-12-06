# Portfolio Project Manager

A local Python + FastAPI desktop web application for managing `projects.json` for your static portfolio website.  
`PortfolioProjectManager` stays local and version-controlled in Git (never hosted as a backend server)—when you push updates to `projects.json`, your deployed portfolio fetches the latest JSON directly from the repository.

Launching `main.py` starts a local FastAPI server and opens the manager in Microsoft Edge / Chrome **App Mode** (a dedicated frameless window with crisp vector SVG icons, modern scrollbars, and custom controls).

---

## Project Structure

```text
PortfolioProjectManager/
├── .venv/                  # Local Python virtual environment
├── JSONHandler/            # Atomic JSON read/insert/update/delete + ID uniqueness checks
│   ├── read.py
│   ├── insert.py
│   ├── update.py
│   └── delete.py
├── ProjectHandler/         # Data model, URL validation, CRUD wrappers, GitHub importer
│   ├── models.py
│   ├── add_project.py
│   ├── update_project.py
│   ├── remove_project.py
│   └── import_git.py
├── UI/                     # FastAPI API server and modern card-based Web UI
│   ├── server.py
│   └── web/
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── tests/                  # Unit & FastAPI integration tests (pytest)
│   └── test_manager.py
├── main.py                 # App-mode desktop launcher
├── projects.json           # Canonical project data consumed by the portfolio
├── requirements.txt        # Python dependencies for .venv
└── README.md
```

---

## Virtual Environment Setup

All dependencies and commands run inside `PortfolioProjectManager/.venv`.

### 1. Create the virtual environment (if not already present)

From inside `PortfolioProjectManager/`:

```powershell
python -m venv .venv
```

### 2. Activate the virtual environment

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
.venv\Scripts\activate.bat
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

### 3. Install dependencies inside `.venv`

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## Running the Manager

From inside `PortfolioProjectManager/`:

```powershell
.\.venv\Scripts\python.exe main.py
```

This starts FastAPI on `http://127.0.0.1:8765` (or the next free port) and automatically opens it in native App Mode.

---

## Features

1. **Modern Card-Based View, Drag-and-Drop Reorder, Search & Filter**
   - Responsive card grid with crisp vector SVG icons (GitHub, Live Globe, Edit, Delete).
   - Drag and drop project cards in **All Projects** view to reorder them in real time—`projects.json` updates immediately and sequential IDs (`1..N`) are reassigned to match your chosen display order.
   - Project IDs are hidden on home cards and shown inside the **Edit Project** modal (`ID #<n>`), while strict unique-ID enforcement ensures no two projects share an ID.
   - Instant search across project name, description, Git URL, and deployment URL, plus **All Projects / Active (Unarchived) / On GitHub / Deployed Live / Archived** filter.
2. **Add / Update / Archive / Bulk Delete / Delete All**
   - URL validation verifies `http://` or `https://` URLs with valid domains before inserting or updating.
   - Toggle **Archive / Unarchive** directly on any card (or in the Edit modal) to set `is_archived` and hide/restore projects on the static portfolio page without deleting them.
   - Select multiple project cards with checkboxes (or **Select All**) for **Delete Selected (N)**, delete a single card directly, or clear everything via **Delete All**.
   - Writes to `projects.json` atomically to prevent file corruption.
3. **Import from GitHub (Duplicate-Safe Review & Edit)**
   - Enter a GitHub username (e.g., `RohitSingh-04`), profile URL, or single repository URL (plus optional Personal Access Token).
   - Repositories already present in `projects.json` are marked **`Already Added`** with a lock icon and disabled so they cannot be imported again (with an optional **Hide Already Added** toggle).
   - Mark new repositories to **Keep**, edit their details right inside the modal before adding, and import in one batch.

---

## `projects.json` Schema

Each entry in `projects.json` follows this structure:

```json
{
    "id": 1,
    "project-name": "Musivan Platform",
    "desc": "End-to-end distributed music streaming web application...",
    "on-git": true,
    "is_deployed": true,
    "git_url": "https://github.com/RohitSingh-04",
    "deployement_url": "https://rohiyaa.pythonanywhere.com/",
    "icon_url": "",
    "is_archived": false
}
```

---

## Connecting to the Static Portfolio

The sibling `../portfolio/` static site reads projects via `portfolio/assets/js/fetch_project.js`:

- **Development (default):** Fetches `../PortfolioProjectManager/projects.json`. Serve the parent `Portfolio/` directory with a local static server:
  ```powershell
  python -m http.server 8000
  ```
  Then visit `http://localhost:8000/portfolio/`.
- **Production:** Push `PortfolioProjectManager/projects.json` to GitHub and set `DEPLOYED_PROJECT_JSON_URL` in `portfolio/assets/js/fetch_project.js` to your raw `projects.json` URL.

---

## Running Tests

From inside `PortfolioProjectManager/`:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```
