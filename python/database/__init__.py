"""
STORYTELLER by Unpredictable Sound
Database models for tracks, folders, and saved sets
"""

from sqlalchemy import create_engine, Column, Integer, Float, String, Boolean, Text, DateTime, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import json
import os

Base = declarative_base()

# Association table for sets and tracks
set_tracks = Table(
    'set_tracks', Base.metadata,
    Column('set_id', Integer, ForeignKey('saved_sets.id')),
    Column('track_id', Integer, ForeignKey('tracks.id')),
    Column('position', Integer)
)


class Folder(Base):
    __tablename__ = 'folders'
    
    id = Column(Integer, primary_key=True)
    path = Column(String(1024), unique=True, nullable=False)
    name = Column(String(256))
    last_scanned = Column(DateTime)
    track_count = Column(Integer, default=0)
    
    tracks = relationship('Track', back_populates='folder', cascade='all, delete-orphan')


class Track(Base):
    __tablename__ = 'tracks'
    
    id = Column(Integer, primary_key=True)
    folder_id = Column(Integer, ForeignKey('folders.id'))
    
    # File info
    filepath = Column(String(1024), unique=True, nullable=False)
    filename = Column(String(256))
    title = Column(String(256))
    artist = Column(String(256))
    album = Column(String(256))
    genre = Column(String(128))
    duration = Column(Float)  # seconds
    
    # Basic analysis
    bpm = Column(Float)
    key = Column(String(8))  # e.g., "8A", "11B"
    key_confidence = Column(Float)
    
    # Energy metrics
    energy = Column(Float)
    energy_variance = Column(Float)
    loudness_db = Column(Float)
    
    # Spectral characteristics
    brightness = Column(Float)
    warmth = Column(Float)
    darkness = Column(Float)
    presence = Column(Float)
    
    # Bass analysis
    bass_weight = Column(Float)
    bass_texture = Column(Float)
    bass_movement = Column(Float)
    sub_bass = Column(Float)
    
    # Rhythm analysis
    percussion_density = Column(Float)
    groove_strength = Column(Float)
    harmonic_ratio = Column(Float)
    groove_swing = Column(Float)
    
    # Texture analysis
    atmosphere = Column(Float)
    density = Column(Float)
    movement = Column(Float)
    tension = Column(Float)
    
    # Structure
    has_breakdown = Column(Boolean)
    breakdown_position = Column(Float)
    drop_intensity = Column(Float)
    buildup_count = Column(Integer)
    
    # Feature vectors (stored as JSON)
    mfcc_mean = Column(Text)  # JSON array
    chroma_mean = Column(Text)  # JSON array
    spectral_contrast = Column(Text)  # JSON array
    
    # Waveform data for visualization
    waveform_peaks = Column(Text)  # JSON array of peak values
    
    # Analysis metadata
    analyzed_at = Column(DateTime)
    analysis_version = Column(String(16))
    
    folder = relationship('Folder', back_populates='tracks')
    
    def to_dict(self):
        return {
            'id': self.id,
            'filepath': self.filepath,
            'filename': self.filename,
            'title': self.title or self.filename,
            'artist': self.artist or 'Unknown',
            'album': self.album,
            'genre': self.genre or 'Unknown',
            'duration': self.duration,
            'bpm': round(self.bpm, 1) if self.bpm else None,
            'key': self.key,
            'energy': round(self.energy, 1) if self.energy else None,
            'brightness': self.brightness,
            'warmth': self.warmth,
            'bass_weight': self.bass_weight,
            'percussion_density': self.percussion_density,
            'atmosphere': self.atmosphere,
            'tension': self.tension,
            'has_breakdown': self.has_breakdown,
            'waveform_peaks': json.loads(self.waveform_peaks) if self.waveform_peaks else None,
        }


class SavedSet(Base):
    __tablename__ = 'saved_sets'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(256), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Set parameters
    set_type = Column(String(64))
    vibe = Column(String(64))
    context = Column(Text)
    target_length = Column(String(32))  # "5 tracks", "2h", etc.
    
    # AI narrative (optional)
    narrative = Column(Text)
    
    # Energy curve (JSON array)
    energy_curve = Column(Text)
    
    # Track IDs in order (JSON array)
    track_ids = Column(Text)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'set_type': self.set_type,
            'vibe': self.vibe,
            'context': self.context,
            'target_length': self.target_length,
            'narrative': self.narrative,
            'energy_curve': json.loads(self.energy_curve) if self.energy_curve else None,
            'track_ids': json.loads(self.track_ids) if self.track_ids else [],
        }


class Database:
    def __init__(self, db_path='data/storyteller.db'):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.engine = create_engine(f'sqlite:///{db_path}', echo=False)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
    
    def get_session(self):
        return self.Session()
    
    def close(self):
        self.engine.dispose()
