"""
STORYTELLER by Unpredictable Sound
Main Flask application
"""

from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import os
import json
import threading
from datetime import datetime
from pathlib import Path

from config import SUPPORTED_FORMATS, JOURNEY_PRESETS, VIBE_PRESETS, GENRE_CATEGORIES
from database import Database, Track, Folder, SavedSet
from analyzer import AudioAnalyzer, SimilarityEngine, SetBuilder

app = Flask(__name__)
CORS(app)

# Initialize components
db = Database()
analyzer = AudioAnalyzer()
similarity = SimilarityEngine()
set_builder = SetBuilder(similarity)

# Analysis progress tracking
analysis_progress = {
    'running': False,
    'current': 0,
    'total': 0,
    'current_file': '',
    'errors': []
}


# ─────────────────────────────────────────────────────────────────────────────
# PAGES
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


# ─────────────────────────────────────────────────────────────────────────────
# API: STATUS
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/api/status')
def get_status():
    session = db.get_session()
    try:
        track_count = session.query(Track).count()
        folder_count = session.query(Folder).count()
        set_count = session.query(SavedSet).count()
        return jsonify({
            'tracks': track_count,
            'folders': folder_count,
            'saved_sets': set_count
        })
    finally:
        session.close()


# ─────────────────────────────────────────────────────────────────────────────
# API: FOLDERS
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/api/folders', methods=['GET'])
def get_folders():
    session = db.get_session()
    try:
        folders = session.query(Folder).all()
        return jsonify([{
            'id': f.id,
            'path': f.path,
            'name': f.name,
            'track_count': f.track_count,
            'last_scanned': f.last_scanned.isoformat() if f.last_scanned else None
        } for f in folders])
    finally:
        session.close()


@app.route('/api/folders', methods=['POST'])
def add_folder():
    data = request.json
    path = data.get('path', '').strip()
    
    if not path or not os.path.isdir(path):
        return jsonify({'error': 'Invalid folder path'}), 400
    
    session = db.get_session()
    try:
        existing = session.query(Folder).filter_by(path=path).first()
        if existing:
            return jsonify({'error': 'Folder already added'}), 400
        
        folder = Folder(
            path=path,
            name=os.path.basename(path) or path,
            track_count=0
        )
        session.add(folder)
        session.commit()
        
        return jsonify({
            'id': folder.id,
            'path': folder.path,
            'name': folder.name,
            'track_count': 0
        })
    finally:
        session.close()


@app.route('/api/folders/<int:folder_id>', methods=['DELETE'])
def delete_folder(folder_id):
    session = db.get_session()
    try:
        folder = session.query(Folder).get(folder_id)
        if not folder:
            return jsonify({'error': 'Folder not found'}), 404
        
        session.delete(folder)
        session.commit()
        return jsonify({'success': True})
    finally:
        session.close()


# ─────────────────────────────────────────────────────────────────────────────
# API: ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────

def run_analysis(folder_ids=None):
    """Background analysis task."""
    global analysis_progress
    
    session = db.get_session()
    try:
        if folder_ids:
            folders = session.query(Folder).filter(Folder.id.in_(folder_ids)).all()
        else:
            folders = session.query(Folder).all()
        
        # Collect all audio files
        files_to_analyze = []
        for folder in folders:
            if not os.path.isdir(folder.path):
                continue
            
            for root, _, files in os.walk(folder.path):
                for f in files:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in SUPPORTED_FORMATS:
                        filepath = os.path.join(root, f)
                        files_to_analyze.append((folder, filepath, f))
        
        analysis_progress['total'] = len(files_to_analyze)
        analysis_progress['current'] = 0
        analysis_progress['errors'] = []
        
        for folder, filepath, filename in files_to_analyze:
            analysis_progress['current_file'] = filename
            
            try:
                # Check if already analyzed
                existing = session.query(Track).filter_by(filepath=filepath).first()
                if existing and existing.analyzed_at:
                    analysis_progress['current'] += 1
                    continue
                
                # Run analysis
                features = analyzer.analyze(filepath)
                
                if features:
                    # Get metadata from file
                    try:
                        from mutagen import File as MutagenFile
                        audio = MutagenFile(filepath, easy=True)
                        title = audio.get('title', [filename])[0] if audio else filename
                        artist = audio.get('artist', ['Unknown'])[0] if audio else 'Unknown'
                        album = audio.get('album', [None])[0] if audio else None
                        genre = audio.get('genre', [None])[0] if audio else None
                    except:
                        title = filename
                        artist = 'Unknown'
                        album = None
                        genre = None
                    
                    if existing:
                        track = existing
                    else:
                        track = Track(filepath=filepath, filename=filename, folder_id=folder.id)
                        session.add(track)
                    
                    # Update track with features
                    track.title = title
                    track.artist = artist
                    track.album = album
                    track.genre = genre
                    track.duration = features.get('duration')
                    track.bpm = features.get('bpm')
                    track.key = features.get('key')
                    track.key_confidence = features.get('key_confidence')
                    track.energy = features.get('energy')
                    track.energy_variance = features.get('energy_variance')
                    track.loudness_db = features.get('loudness_db')
                    track.brightness = features.get('brightness')
                    track.warmth = features.get('warmth')
                    track.darkness = features.get('darkness')
                    track.presence = features.get('presence')
                    track.bass_weight = features.get('bass_weight')
                    track.bass_texture = features.get('bass_texture')
                    track.bass_movement = features.get('bass_movement')
                    track.sub_bass = features.get('sub_bass')
                    track.percussion_density = features.get('percussion_density')
                    track.groove_strength = features.get('groove_strength')
                    track.harmonic_ratio = features.get('harmonic_ratio')
                    track.groove_swing = features.get('groove_swing')
                    track.atmosphere = features.get('atmosphere')
                    track.density = features.get('density')
                    track.movement = features.get('movement')
                    track.tension = features.get('tension')
                    track.has_breakdown = features.get('has_breakdown')
                    track.breakdown_position = features.get('breakdown_position')
                    track.drop_intensity = features.get('drop_intensity')
                    track.buildup_count = features.get('buildup_count')
                    track.mfcc_mean = features.get('mfcc_mean')
                    track.chroma_mean = features.get('chroma_mean')
                    track.spectral_contrast = features.get('spectral_contrast')
                    track.waveform_peaks = features.get('waveform_peaks')
                    track.analyzed_at = datetime.utcnow()
                    track.analysis_version = '1.0'
                    
                    session.commit()
            
            except Exception as e:
                analysis_progress['errors'].append(f"{filename}: {str(e)}")
            
            analysis_progress['current'] += 1
        
        # Update folder track counts
        for folder in folders:
            folder.track_count = session.query(Track).filter_by(folder_id=folder.id).count()
            folder.last_scanned = datetime.utcnow()
        session.commit()
        
    finally:
        session.close()
        analysis_progress['running'] = False


@app.route('/api/analyze', methods=['POST'])
def start_analysis():
    global analysis_progress

    if analysis_progress['running']:
        return jsonify({'error': 'Analysis already running'}), 400

    # Check there are folders to analyze
    session = db.get_session()
    try:
        folder_count = session.query(Folder).count()
    finally:
        session.close()

    if folder_count == 0:
        return jsonify({'error': 'No folders added yet. Add a music folder first.'}), 400

    data = request.json or {}
    folder_ids = data.get('folder_ids')

    analysis_progress['running'] = True
    analysis_progress['current'] = 0
    analysis_progress['total'] = 0
    analysis_progress['errors'] = []

    thread = threading.Thread(target=run_analysis, args=(folder_ids,))
    thread.start()

    return jsonify({'started': True})


@app.route('/api/analyze/progress')
def get_analysis_progress():
    return jsonify(analysis_progress)


# ─────────────────────────────────────────────────────────────────────────────
# API: TRACKS
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/api/tracks')
def get_tracks():
    session = db.get_session()
    try:
        folder_id = request.args.get('folder_id', type=int)
        genre = request.args.get('genre')
        search = request.args.get('search', '').strip()
        
        query = session.query(Track)
        
        if folder_id:
            query = query.filter_by(folder_id=folder_id)
        
        if genre and genre != 'All Genres':
            query = query.filter(Track.genre.ilike(f'%{genre}%'))
        
        if search:
            query = query.filter(
                (Track.title.ilike(f'%{search}%')) |
                (Track.artist.ilike(f'%{search}%'))
            )
        
        tracks = query.all()
        return jsonify([t.to_dict() for t in tracks])
    finally:
        session.close()


@app.route('/api/tracks/<int:track_id>')
def get_track(track_id):
    session = db.get_session()
    try:
        track = session.query(Track).get(track_id)
        if not track:
            return jsonify({'error': 'Track not found'}), 404
        return jsonify(track.to_dict())
    finally:
        session.close()


@app.route('/api/audio/<int:track_id>')
def serve_audio(track_id):
    """Serve audio file for playback."""
    session = db.get_session()
    try:
        track = session.query(Track).get(track_id)
        if not track or not os.path.exists(track.filepath):
            return jsonify({'error': 'Track not found'}), 404
        
        return send_file(track.filepath)
    finally:
        session.close()


# ─────────────────────────────────────────────────────────────────────────────
# API: SIMILARITY
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/api/similar/<int:track_id>')
def get_similar_tracks(track_id):
    session = db.get_session()
    try:
        track = session.query(Track).get(track_id)
        if not track:
            return jsonify({'error': 'Track not found'}), 404
        
        all_tracks = session.query(Track).all()
        similar = similarity.find_similar_tracks(track, all_tracks, limit=10)
        
        return jsonify([{
            'track': t.to_dict(),
            'similarity': round(s, 3)
        } for t, s in similar])
    finally:
        session.close()


# ─────────────────────────────────────────────────────────────────────────────
# API: SET BUILDING
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/api/presets')
def get_presets():
    return jsonify({
        'journeys': JOURNEY_PRESETS,
        'vibes': VIBE_PRESETS,
        'genres': GENRE_CATEGORIES
    })


@app.route('/api/build-set', methods=['POST'])
def build_set():
    data = request.json
    
    session = db.get_session()
    try:
        # Get tracks to choose from
        folder_id = data.get('folder_id')
        genre = data.get('genre')
        
        query = session.query(Track).filter(Track.analyzed_at.isnot(None))
        
        if folder_id:
            query = query.filter_by(folder_id=folder_id)
        if genre and genre != 'All Genres':
            query = query.filter(Track.genre.ilike(f'%{genre}%'))
        
        tracks = query.all()
        
        if len(tracks) < 3:
            return jsonify({'error': 'Not enough analyzed tracks'}), 400
        
        # Build the set
        result = set_builder.build_set(tracks, {
            'set_type': data.get('set_type', 'peak_time'),
            'vibe': data.get('vibe', 'balanced'),
            'length': data.get('length', '5 tracks'),
            'context': data.get('context', ''),
            'energy_curve': data.get('energy_curve')
        })
        
        return jsonify({
            'tracks': [t.to_dict() for t in result['tracks']],
            'energy_curve': result['energy_curve']
        })
    finally:
        session.close()


@app.route('/api/reorder-set', methods=['POST'])
def reorder_set():
    """Reorder tracks based on a custom energy curve."""
    data = request.json
    track_ids = data.get('track_ids', [])
    energy_curve = data.get('energy_curve', [])
    
    if not track_ids or not energy_curve:
        return jsonify({'error': 'Missing track_ids or energy_curve'}), 400
    
    session = db.get_session()
    try:
        tracks = session.query(Track).filter(Track.id.in_(track_ids)).all()
        tracks_dict = {t.id: t for t in tracks}
        ordered_tracks = [tracks_dict[tid] for tid in track_ids if tid in tracks_dict]
        
        reordered = set_builder.reorder_by_energy(ordered_tracks, energy_curve)
        
        return jsonify({
            'tracks': [t.to_dict() for t in reordered]
        })
    finally:
        session.close()


# ─────────────────────────────────────────────────────────────────────────────
# API: SAVED SETS
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/api/sets', methods=['GET'])
def get_saved_sets():
    session = db.get_session()
    try:
        sets = session.query(SavedSet).order_by(SavedSet.updated_at.desc()).all()
        return jsonify([s.to_dict() for s in sets])
    finally:
        session.close()


@app.route('/api/sets', methods=['POST'])
def save_set():
    data = request.json
    
    session = db.get_session()
    try:
        saved_set = SavedSet(
            name=data.get('name', 'Untitled Set'),
            set_type=data.get('set_type'),
            vibe=data.get('vibe'),
            context=data.get('context'),
            target_length=data.get('target_length'),
            narrative=data.get('narrative'),
            energy_curve=json.dumps(data.get('energy_curve', [])),
            track_ids=json.dumps(data.get('track_ids', []))
        )
        session.add(saved_set)
        session.commit()
        
        return jsonify(saved_set.to_dict())
    finally:
        session.close()


@app.route('/api/sets/<int:set_id>', methods=['GET'])
def get_saved_set(set_id):
    session = db.get_session()
    try:
        saved_set = session.query(SavedSet).get(set_id)
        if not saved_set:
            return jsonify({'error': 'Set not found'}), 404
        
        # Also fetch the tracks
        track_ids = json.loads(saved_set.track_ids) if saved_set.track_ids else []
        tracks = session.query(Track).filter(Track.id.in_(track_ids)).all()
        tracks_dict = {t.id: t for t in tracks}
        ordered_tracks = [tracks_dict[tid].to_dict() for tid in track_ids if tid in tracks_dict]
        
        result = saved_set.to_dict()
        result['tracks'] = ordered_tracks
        
        return jsonify(result)
    finally:
        session.close()


@app.route('/api/sets/<int:set_id>', methods=['PUT'])
def update_saved_set(set_id):
    data = request.json
    
    session = db.get_session()
    try:
        saved_set = session.query(SavedSet).get(set_id)
        if not saved_set:
            return jsonify({'error': 'Set not found'}), 404
        
        if 'name' in data:
            saved_set.name = data['name']
        if 'track_ids' in data:
            saved_set.track_ids = json.dumps(data['track_ids'])
        if 'energy_curve' in data:
            saved_set.energy_curve = json.dumps(data['energy_curve'])
        if 'narrative' in data:
            saved_set.narrative = data['narrative']
        
        session.commit()
        return jsonify(saved_set.to_dict())
    finally:
        session.close()


@app.route('/api/sets/<int:set_id>', methods=['DELETE'])
def delete_saved_set(set_id):
    session = db.get_session()
    try:
        saved_set = session.query(SavedSet).get(set_id)
        if not saved_set:
            return jsonify({'error': 'Set not found'}), 404
        
        session.delete(saved_set)
        session.commit()
        return jsonify({'success': True})
    finally:
        session.close()


# ─────────────────────────────────────────────────────────────────────────────
# API: EXPORT
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/api/export/m3u', methods=['POST'])
def export_m3u():
    data = request.json
    track_ids = data.get('track_ids', [])
    name = data.get('name', 'playlist')
    
    session = db.get_session()
    try:
        tracks = session.query(Track).filter(Track.id.in_(track_ids)).all()
        tracks_dict = {t.id: t for t in tracks}
        ordered = [tracks_dict[tid] for tid in track_ids if tid in tracks_dict]
        
        lines = ['#EXTM3U']
        for t in ordered:
            duration = int(t.duration) if t.duration else -1
            lines.append(f'#EXTINF:{duration},{t.artist} - {t.title}')
            lines.append(t.filepath)
        
        content = '\n'.join(lines)
        
        # Save to temp file and return
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.m3u', delete=False) as f:
            f.write(content)
            temp_path = f.name
        
        return send_file(temp_path, as_attachment=True, download_name=f'{name}.m3u')
    finally:
        session.close()


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    # use_reloader=False prevents Flask from spawning a child process,
    # which ensures Electron can cleanly kill the server on close.
    app.run(debug=False, host='0.0.0.0', port=5050, use_reloader=False)
