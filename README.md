# AI Voting System
Developed by Vipin Kushwaha

A Flask and OpenCV voting demo with face verification and liveness checks (eye blink and head turn).

## Requirements
1. Python 3.12 or newer, 64-bit (tick "Add Python to PATH")
2. VS Code with the Python extension

## Setup on Windows (once)
1. Use "Extract All" on the ZIP.
2. Double-click `setup.bat` (internet required).
3. Create the admin username and password (at least 12 characters).

## Run
1. In VS Code: File > Open Folder > `AI_Voting_System`
2. Press `F5`.
3. Open http://127.0.0.1:5000 (admin: http://127.0.0.1:5000/admin/login)

## First use
Log in as admin, add candidates, create and start an election, then add a voter.

## Face verification
Press Verify Face and follow the prompts: look straight, then blink and turn your head (random order), then look straight again. You have 40 seconds. If the checks are too strict or too loose, adjust the values at the top of `liveness.py`.

## macOS / Linux
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python init_db.py
    python create_admin.py
    python app.py

## Limitations
Academic demo only, not for real elections. The liveness check stops simple printed photos, but a prepared video or deepfake may pass. The face match threshold is not scientifically validated.
# AI_Voting_System
