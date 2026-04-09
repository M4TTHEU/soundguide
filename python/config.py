"""
STORYTELLER by Unpredictable Sound
Configuration and constants
"""

# Audio analysis settings
SAMPLE_RATE = 22050
HOP_LENGTH = 512
N_FFT = 2048
N_MELS = 128

# Supported audio formats
SUPPORTED_FORMATS = {'.mp3', '.wav', '.flac', '.aiff', '.m4a', '.ogg', '.opus', '.wma'}

# Sonic dimensions for similarity matching
DEFAULT_SIMILARITY_WEIGHTS = {
    'energy': 1.0,
    'brightness': 1.0,
    'warmth': 1.0,
    'bass_weight': 1.2,
    'bass_texture': 1.0,
    'percussion_density': 1.1,
    'harmonic_ratio': 0.9,
    'groove_strength': 1.0,
    'atmosphere': 1.1,
    'tension': 0.8,
    'density': 0.9,
    'movement': 0.9,
    'bpm': 0.3,
    'camelot': 0.4,
}

# Journey presets (energy curves)
JOURNEY_PRESETS = {
    'peak_time': {
        'name': 'Peak Time',
        'description': 'Main floor, build to peak and sustain',
        'curve': [0.4, 0.5, 0.65, 0.8, 0.9, 1.0, 0.95, 0.85, 0.7]
    },
    'opening': {
        'name': 'Opening Set',
        'description': 'Slow build, set the mood',
        'curve': [0.2, 0.25, 0.35, 0.45, 0.55, 0.65, 0.7, 0.75]
    },
    'closing': {
        'name': 'Closing Set',
        'description': 'Euphoric comedown',
        'curve': [0.8, 0.85, 0.9, 0.85, 0.75, 0.6, 0.45, 0.3]
    },
    'deep_journey': {
        'name': 'Deep Journey',
        'description': 'Hypnotic, subtle dynamics',
        'curve': [0.4, 0.45, 0.5, 0.55, 0.6, 0.55, 0.5, 0.45]
    },
    'festival': {
        'name': 'Festival',
        'description': 'Big energy, anthemic peaks',
        'curve': [0.5, 0.6, 0.75, 0.9, 1.0, 0.95, 1.0, 0.8]
    },
    'sunrise': {
        'name': 'Sunrise',
        'description': 'Spiritual, emotional arc',
        'curve': [0.3, 0.4, 0.55, 0.7, 0.8, 0.75, 0.6, 0.4]
    }
}

# Vibe presets
VIBE_PRESETS = {
    'melodic': {
        'name': 'Melodic & Emotional',
        'weights': {'atmosphere': 1.3, 'harmonic_ratio': 1.2, 'warmth': 1.1}
    },
    'dark': {
        'name': 'Dark & Driving',
        'weights': {'bass_weight': 1.3, 'percussion_density': 1.2, 'tension': 1.1}
    },
    'euphoric': {
        'name': 'Euphoric & Uplifting',
        'weights': {'brightness': 1.3, 'energy': 1.2, 'movement': 1.1}
    },
    'hypnotic': {
        'name': 'Hypnotic & Repetitive',
        'weights': {'groove_strength': 1.3, 'density': 0.8, 'movement': 0.9}
    },
    'balanced': {
        'name': 'Balanced Journey',
        'weights': {}  # Use defaults
    },
    'organic': {
        'name': 'Organic & Deep',
        'weights': {'warmth': 1.2, 'atmosphere': 1.1, 'bass_texture': 1.1}
    }
}

# Camelot wheel for key compatibility
CAMELOT_WHEEL = {
    'C': '8B', 'Db': '3B', 'D': '10B', 'Eb': '5B', 'E': '12B', 'F': '7B',
    'Gb': '2B', 'G': '9B', 'Ab': '4B', 'A': '11B', 'Bb': '6B', 'B': '1B',
    'Am': '8A', 'Bbm': '3A', 'Bm': '10A', 'Cm': '5A', 'C#m': '12A', 'Dm': '7A',
    'Ebm': '2A', 'Em': '9A', 'Fm': '4A', 'F#m': '11A', 'Gm': '6A', 'G#m': '1A',
}

# Reverse lookup
CAMELOT_TO_KEY = {v: k for k, v in CAMELOT_WHEEL.items()}

# Genre categories for classification
GENRE_CATEGORIES = [
    'Melodic Techno',
    'Progressive House', 
    'Tech House',
    'Deep House',
    'Minimal',
    'Techno',
    'House',
    'Afro House',
    'Organic House',
    'Trance',
    'Electro',
    'Breaks',
]

# Brand colors
COLORS = {
    'primary': '#A91B60',
    'secondary': '#7B2D8E',
    'tertiary': '#3D3D91',
    'text': '#D4C5A9',
    'text_dim': '#777770',
    'bg': '#070707',
    'surface': '#0e0e0e',
    'raised': '#161616',
}
