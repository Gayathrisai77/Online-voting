from pydantic import BaseModel
from typing import Optional, List
import datetime

class AdminBase(BaseModel):
    username: str

class AdminCreate(AdminBase):
    password: str

class VoterBase(BaseModel):
    name: str
    age: int
    voter_id: str

class VoterCreate(VoterBase):
    pass # Photo is handled separately in endpoints

class Voter(VoterBase):
    id: int
    photo_path: Optional[str] = None
    photo_data: Optional[str] = None
    has_voted: bool
    
    class Config:
        from_attributes = True

class CandidateBase(BaseModel):
    name: str
    party: str

class CandidateCreate(CandidateBase):
    pass

class Candidate(CandidateBase):
    id: int
    class Config:
        from_attributes = True

class PartyBase(BaseModel):
    name: str
    logo_url: Optional[str] = None

class PartyCreate(PartyBase):
    pass

class Party(PartyBase):
    id: int
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class ChatRequest(BaseModel):
    query: str

class ChatResponse(BaseModel):
    response: str

class VoteCreate(BaseModel):
    voter_id_str: str
    candidate_id: int

class AdminLogin(BaseModel):
    username: str
    password: str
