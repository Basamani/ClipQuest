# ClipQuest Mobile UI Demo

Standalone local mobile-first UI prototype using static sample data only.
Does not connect to the ClipQuest1 database, authentication, transcription backend, or GitHub.

## Prerequisites

Python must be installed. If Streamlit is not installed yet, install it with:

```powershell
pip install streamlit
```

## Run locally

```powershell
streamlit run ClipQuest_Mobile_Demo/app.py --server.port 8503
```

## Preview in Chrome mobile device view

1. Open `http://localhost:8503` in Chrome.
2. Press `F12` (or `Ctrl+Shift+I`) to open DevTools.
3. Click the **Toggle device toolbar** icon (or press `Ctrl+Shift+M`).
4. Pick an Android preset such as **Pixel 7 (412×915)** or **Samsung Galaxy S20 Ultra (412×915)**, or set **360×800**.
