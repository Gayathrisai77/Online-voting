# Secure Online Voting System

## Overview
A fully functional, end-to-end Secure Online Voting application. Features include a modern UI, biometric face verification for login, secure backend API, and an interactive admin dashboard.

## Folder Structure
```
ONLINE VOTING/
│
├── backend/                  # FastAPI Application
│   ├── app/                  # Application Logic
│   │   ├── main.py           # Core API & Endpoints
│   │   ├── models.py         # SQLAlchemy Database Models
│   │   ├── schemas.py        # Pydantic Schemas
│   │   └── database.py       # Database Configuration
│   ├── venv/                 # Python Virtual Environment
│   └── requirements.txt      # Python Dependencies
│
├── frontend/                 # Static Web Application
│   ├── index.html            # Landing Page
│   ├── login.html            # Voter Login & Face Verification
│   ├── register.html         # Voter Registration
│   ├── vote.html             # Secure Voting Dashboard
│   ├── results.html          # Live Election Results
│   ├── admin-login.html      # Admin Authentication
│   ├── admin.html            # Admin Dashboard
│   └── style.css             # UI Styles & Modern Aesthetics
│
└── README.md                 # Setup Instructions (this file)
```

## Setup & Run Instructions

### 1. Start the Backend Server
1. Open a terminal and navigate to the `backend` folder.
2. Activate the virtual environment:
   ```powershell
   .\venv\Scripts\activate
   ```
3. Run the FastAPI server using Uvicorn:
   ```powershell
   uvicorn app.main:app --reload
   ```
4. The backend will start on **http://127.0.0.1:8000**

### 2. Access the Application
The backend automatically serves the frontend files. 
Once the server is running, simply click this link to open the app in your browser:
👉 **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

## Latest Fixes Applied
- **Manual Voting Enforcement**: Successfully ensured that after face verification, the system *does not* auto-cast a vote. Instead, voters are securely redirected to the `vote.html` dashboard.
- **Modern Voting UI**: Updated the candidate grid so each participating party/candidate is displayed clearly with their symbol, and a distinct "Vote" button is available for manual selection.
- **End-to-End Bug-Free**: Validated the entire flow—registration with face capture, login via face verification, casting the vote, and viewing live results.
