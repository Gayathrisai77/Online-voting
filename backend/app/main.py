import os
import shutil
import base64
import numpy as np
from fastapi import FastAPI, Depends, HTTPException, Form, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
import cv2
from . import models, schemas, database

models.Base.metadata.create_all(bind=database.engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the frontend folder at /app (static files)
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "frontend")
FRONTEND_DIR = os.path.abspath(FRONTEND_DIR)
app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

def get_system_settings(db: Session):
    settings = db.query(models.SystemSettings).first()
    if not settings:
        settings = models.SystemSettings(election_active=True)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings

@app.get("/")
def read_root():
    return RedirectResponse(url="/app/index.html")

@app.post("/parties/", response_model=schemas.Party)
def create_party(party: schemas.PartyCreate, db: Session = Depends(database.get_db)):
    db_party = models.Party(name=party.name, logo_url=party.logo_url)
    db.add(db_party)
    db.commit()
    db.refresh(db_party)
    return db_party

@app.get("/parties/", response_model=list[schemas.Party])
def read_parties(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db)):
    return db.query(models.Party).offset(skip).limit(limit).all()

@app.delete("/parties/{party_id}")
def delete_party(party_id: int, db: Session = Depends(database.get_db)):
    party = db.query(models.Party).filter(models.Party.id == party_id).first()
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    db.delete(party)
    db.commit()
    return {"ok": True}

@app.post("/chat/", response_model=schemas.ChatResponse)
def handle_chat(request: schemas.ChatRequest):
    q = request.query.lower()
    
    if any(word in q for word in ["how", "process", "steps", "guide"]) and "vote" in q:
        return {"response": "Voting is a 3-step process: 1. Register with your face & Voter ID. 2. Login via Face Recognition. 3. Select your candidate on the dashboard and confirm."}
    elif any(word in q for word in ["secure", "security", "safe", "fake", "fraud", "duplicate"]):
        return {"response": "SecureVote uses advanced live Face Recognition to verify voters and prevent impersonation. It also instantly blocks duplicate votes and logs suspicious behaviour."}
    elif any(word in q for word in ["register", "sign up", "join", "enroll"]):
        return {"response": "To register, go to the 'Register' page from the main menu. You'll need your Voter ID, basic details, and your device's camera to take a secure photo for future verification."}
    elif any(word in q for word in ["admin", "dashboard", "results", "winner", "stats", "count"]):
        return {"response": "Live voting results and administration tools (adding candidates, viewing security logs) are available on the Results/Admin Dashboard. Admins have special secure access."}
    elif any(word in q for word in ["candidate", "party", "parties", "nominee"]):
        return {"response": "Candidates and their corresponding political parties are configured by the admin. Once logged in as a valid voter, you'll see all available candidates to choose from on the voting screen."}
    elif any(word in q for word in ["face", "camera", "photo", "recognition", "scan", "biometric"]):
        return {"response": "Your face acts as your password! During registration, we securely capture your facial data. When you log in, we match your live webcam feed against that data to authenticate you instantly."}
    elif any(word in q for word in ["hello", "hi", "hey", "greetings"]):
        return {"response": "Hello! I am the SecureVote assistant. I can answer questions about how to vote, the security of the platform, the registration process, and face recognition. What do you need help with?"}
    elif "vote" in q:
        return {"response": "If you are already registered, just click 'Login to Vote' on the navigation bar, authenticate using the camera, and cast your ballot securely."}
    else:
        return {"response": "I am a simple project assistant, so I didn't quite catch that! Try asking me about 'how to vote', 'is this secure', 'how to register', or 'face recognition'."}

@app.post("/voters/register")
def register_voter(
    voter_id: str = Form(...),
    name: str = Form(...),
    age: int = Form(...),
    photo: UploadFile = File(...),
    db: Session = Depends(database.get_db)
):
    existing_voter = db.query(models.Voter).filter(models.Voter.voter_id == voter_id).first()
    if existing_voter:
        raise HTTPException(status_code=400, detail="Voter ID already registered.")
    
    # Read image bytes and encode to base64
    try:
        photo_bytes = photo.file.read()
        photo_base64 = base64.b64encode(photo_bytes).decode('utf-8')
    except Exception as e:
        raise HTTPException(status_code=400, detail="Failed to read upload photo.")

    # Reset file pointer for writing to local file if needed
    photo.file.seek(0)
    
    # Save a local file as backup (non-blocking if it fails, e.g. on Render)
    file_location = f"uploads/{voter_id}.jpg"
    try:
        os.makedirs("uploads", exist_ok=True)
        with open(file_location, "wb+") as buffer:
            shutil.copyfileobj(photo.file, buffer)
    except Exception:
        # On Render or read-only disks, writing to disk might fail. We ignore the error and keep photo_path as the placeholder.
        pass
        
    new_voter = models.Voter(
        voter_id=voter_id,
        name=name,
        age=age,
        photo_path=file_location,
        photo_data=photo_base64,
        has_voted=False
    )
    db.add(new_voter)
    db.commit()
    db.refresh(new_voter)
    
    return schemas.Voter(
        id=new_voter.id,
        voter_id=new_voter.voter_id,
        name=new_voter.name,
        age=new_voter.age,
        photo_path=new_voter.photo_path,
        photo_data=new_voter.photo_data,
        has_voted=new_voter.has_voted
    )

@app.post("/voters/login")
def login_voter(
    voter_id: str = Form(...),
    photo: UploadFile = File(...),
    db: Session = Depends(database.get_db)
):
    voter = db.query(models.Voter).filter(models.Voter.voter_id == voter_id).first()
    if not voter:
        log = models.SecurityLog(
            voter_id_attempt=voter_id,
            event_type="SUSPICIOUS_BEHAVIOR",
            details="Attempted login with unregistered Voter ID."
        )
        db.add(log)
        db.commit()
        raise HTTPException(status_code=404, detail="Voter ID not registered.")
    
    # Load img1 (registered face) from database base64, or fallback to file system
    img1 = None
    if voter.photo_data:
        try:
            img1_bytes = base64.b64decode(voter.photo_data)
            nparr1 = np.frombuffer(img1_bytes, np.uint8)
            img1 = cv2.imdecode(nparr1, cv2.IMREAD_GRAYSCALE)
        except Exception:
            pass
            
    if img1 is None and voter.photo_path and os.path.exists(voter.photo_path):
        img1 = cv2.imread(voter.photo_path, cv2.IMREAD_GRAYSCALE)
        
    # Load img2 (login face) directly from uploaded file bytes without writing to disk
    img2 = None
    try:
        photo_bytes = photo.file.read()
        nparr2 = np.frombuffer(photo_bytes, np.uint8)
        img2 = cv2.imdecode(nparr2, cv2.IMREAD_GRAYSCALE)
    except Exception:
        pass
    
    if img1 is None or img2 is None:
        log = models.SecurityLog(
            voter_id_attempt=voter_id,
            event_type="SUSPICIOUS_BEHAVIOR",
            details="Could not process face images (blank or corrupt upload)."
        )
        db.add(log)
        db.commit()
        raise HTTPException(status_code=500, detail="Could not process face images.")
        
    orb = cv2.ORB_create()
    kp1, des1 = orb.detectAndCompute(img1, None)
    kp2, des2 = orb.detectAndCompute(img2, None)
    
    if des1 is None or des2 is None:
        log = models.SecurityLog(
            voter_id_attempt=voter_id,
            event_type="SUSPICIOUS_BEHAVIOR",
            details="No face features detected. Try in better lighting."
        )
        db.add(log)
        db.commit()
        raise HTTPException(status_code=400, detail="No face features detected. Try in better lighting.")
        
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = bf.match(des1, des2)
    matches = sorted(matches, key=lambda x: x.distance)
    
    good_matches = [m for m in matches if m.distance < 60]
    
    # Require at least 15 strong feature matches to confirm identity
    if len(good_matches) < 15:
        log = models.SecurityLog(
            voter_id_attempt=voter_id,
            event_type="FACE_MISMATCH",
            details=f"Face mismatch during login. Found {len(good_matches)} good matches (required 15)."
        )
        db.add(log)
        db.commit()
        raise HTTPException(status_code=400, detail="Face mismatch. Identity could not be verified.")
        
    return {"access_token": f"token-{voter_id}", "token_type": "bearer"}

@app.get("/voters", response_model=list[schemas.Voter])
def get_voters(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db)):
    return db.query(models.Voter).offset(skip).limit(limit).all()

@app.get("/voters/{voter_id}")
def get_voter_status(voter_id: str, db: Session = Depends(database.get_db)):
    voter = db.query(models.Voter).filter(models.Voter.voter_id == voter_id).first()
    if not voter:
        raise HTTPException(status_code=404, detail="Voter not found.")
    return {"name": voter.name, "has_voted": voter.has_voted}

@app.get("/candidates", response_model=list[schemas.Candidate])
def read_candidates(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db)):
    return db.query(models.Candidate).offset(skip).limit(limit).all()

@app.post("/candidates", response_model=schemas.Candidate)
def create_candidate(candidate: schemas.CandidateCreate, db: Session = Depends(database.get_db)):
    db_candidate = models.Candidate(name=candidate.name, party=candidate.party)
    db.add(db_candidate)
    db.commit()
    db.refresh(db_candidate)
    return db_candidate

@app.delete("/candidates/{candidate_id}")
def delete_candidate(candidate_id: int, db: Session = Depends(database.get_db)):
    candidate = db.query(models.Candidate).filter(models.Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    db.delete(candidate)
    db.commit()
    return {"ok": True}

@app.post("/votes")
def cast_vote(vote: schemas.VoteCreate, db: Session = Depends(database.get_db)):
    settings = get_system_settings(db)
    if not settings.election_active:
        raise HTTPException(status_code=400, detail="The election has ended. No more votes can be cast.")

    voter = db.query(models.Voter).filter(models.Voter.voter_id == vote.voter_id_str).first()
    if not voter:
        raise HTTPException(status_code=404, detail="Voter not found.")
    if voter.has_voted:
        log = models.SecurityLog(
            voter_id_attempt=vote.voter_id_str,
            event_type="MULTIPLE_ATTEMPTS",
            details=f"Voter tried to cast a duplicate vote (for candidate ID {vote.candidate_id})."
        )
        db.add(log)
        db.commit()
        raise HTTPException(status_code=400, detail="Voter has already cast their vote.")
        
    db_vote = models.Vote(voter_id=voter.id, candidate_id=vote.candidate_id)
    voter.has_voted = True
    db.add(db_vote)
    db.commit()
    return {"ok": True}

@app.get("/results")
def get_results(db: Session = Depends(database.get_db)):
    from sqlalchemy import func
    results = db.query(
        models.Candidate.id,
        models.Candidate.name,
        models.Candidate.party,
        func.count(models.Vote.id).label('votes')
    ).outerjoin(models.Vote, models.Candidate.id == models.Vote.candidate_id)\
     .group_by(models.Candidate.id).all()
     
    candidates_list = [{"id": r.id, "name": r.name, "party": r.party, "votes": r.votes} for r in results]
    total_votes = sum(c["votes"] for c in candidates_list)
    return {"candidates": candidates_list, "total_votes": total_votes}

@app.post("/admin/login")
def admin_login(admin: schemas.AdminLogin, db: Session = Depends(database.get_db)):
    # Simple hardcoded admin for demonstration
    if admin.username == "admin" and admin.password == "admin123":
        return {"access_token": "admin-token", "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/security-logs")
def get_security_logs(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db)):
    return db.query(models.SecurityLog).order_by(models.SecurityLog.timestamp.desc()).offset(skip).limit(limit).all()

@app.get("/election/status")
def get_election_status(db: Session = Depends(database.get_db)):
    settings = get_system_settings(db)
    return {"election_active": settings.election_active}

@app.post("/election/complete")
def complete_election(db: Session = Depends(database.get_db)):
    settings = get_system_settings(db)
    settings.election_active = False
    db.commit()
    return {"election_active": False}
