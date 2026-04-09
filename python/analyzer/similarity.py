"""
STORYTELLER by Unpredictable Sound
Similarity engine for finding related tracks and building sets
"""

import numpy as np
from config import DEFAULT_SIMILARITY_WEIGHTS, JOURNEY_PRESETS, VIBE_PRESETS


class SimilarityEngine:
    """Computes similarity between tracks across multiple sonic dimensions."""
    
    SONIC_DIMENSIONS = [
        'energy', 'brightness', 'warmth', 'bass_weight', 'bass_texture',
        'percussion_density', 'harmonic_ratio', 'groove_strength',
        'atmosphere', 'tension', 'density', 'movement'
    ]
    
    def __init__(self, weights=None):
        self.weights = weights or DEFAULT_SIMILARITY_WEIGHTS
    
    def compute_similarity(self, track1, track2, custom_weights=None):
        """Compute similarity score between two tracks (0-1, higher = more similar)."""
        weights = custom_weights or self.weights
        
        total_weight = 0
        weighted_diff = 0
        
        for dim in self.SONIC_DIMENSIONS:
            val1 = getattr(track1, dim, None)
            val2 = getattr(track2, dim, None)
            
            if val1 is not None and val2 is not None:
                w = weights.get(dim, 1.0)
                diff = abs(val1 - val2)
                weighted_diff += diff * w
                total_weight += w
        
        # BPM similarity (within 8 BPM is good)
        if track1.bpm and track2.bpm:
            bpm_diff = abs(track1.bpm - track2.bpm) / 8
            bpm_diff = min(1, bpm_diff)
            w = weights.get('bpm', 0.3)
            weighted_diff += bpm_diff * w
            total_weight += w
        
        # Camelot compatibility
        camelot_score = self.camelot_compatibility(track1.key, track2.key)
        w = weights.get('camelot', 0.4)
        weighted_diff += (1 - camelot_score) * w
        total_weight += w
        
        if total_weight == 0:
            return 0.5
        
        similarity = 1 - (weighted_diff / total_weight)
        return max(0, min(1, similarity))
    
    def camelot_compatibility(self, key1, key2):
        """Check Camelot wheel compatibility (1.0 = perfect, 0 = bad)."""
        if not key1 or not key2:
            return 0.5
        
        try:
            num1, letter1 = int(key1[:-1]), key1[-1]
            num2, letter2 = int(key2[:-1]), key2[-1]
        except (ValueError, IndexError):
            return 0.5
        
        # Same key = perfect
        if key1 == key2:
            return 1.0
        
        # Adjacent on wheel (±1)
        if letter1 == letter2:
            diff = abs(num1 - num2)
            if diff == 1 or diff == 11:  # Wrapping 12->1
                return 0.9
        
        # Relative major/minor (same number, different letter)
        if num1 == num2 and letter1 != letter2:
            return 0.85
        
        # Energy boost (+1 and switch)
        if letter1 != letter2:
            diff = (num2 - num1) % 12
            if diff == 1:
                return 0.8
        
        # Two steps away
        if letter1 == letter2:
            diff = abs(num1 - num2)
            if diff == 2 or diff == 10:
                return 0.6
        
        return 0.3
    
    def find_similar_tracks(self, target_track, all_tracks, limit=10, custom_weights=None):
        """Find tracks most similar to the target."""
        similarities = []
        
        for track in all_tracks:
            if track.id == target_track.id:
                continue
            
            score = self.compute_similarity(target_track, track, custom_weights)
            similarities.append((track, score))
        
        # Sort by similarity (highest first)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:limit]
    
    def find_transition_candidates(self, from_track, all_tracks, direction='maintain', limit=10):
        """Find good transition candidates based on direction.
        
        direction: 'maintain' (same energy), 'build' (increase), 'release' (decrease)
        """
        candidates = []
        
        for track in all_tracks:
            if track.id == from_track.id:
                continue
            
            base_score = self.compute_similarity(from_track, track)
            
            # Adjust based on direction
            if from_track.energy and track.energy:
                energy_diff = track.energy - from_track.energy
                
                if direction == 'build' and energy_diff > 0:
                    bonus = min(0.2, energy_diff * 0.1)
                    base_score += bonus
                elif direction == 'release' and energy_diff < 0:
                    bonus = min(0.2, abs(energy_diff) * 0.1)
                    base_score += bonus
                elif direction == 'maintain' and abs(energy_diff) < 1:
                    base_score += 0.1
            
            candidates.append((track, base_score))
        
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[:limit]


class SetBuilder:
    """Builds DJ sets based on parameters and energy curves."""
    
    def __init__(self, similarity_engine=None):
        self.engine = similarity_engine or SimilarityEngine()
    
    def build_set(self, tracks, params):
        """Build a set based on parameters.
        
        params: {
            'set_type': 'peak_time',
            'vibe': 'melodic',
            'length': '5 tracks' or '2h',
            'context': 'optional notes',
            'energy_curve': [0.3, 0.5, 0.8, 1.0, 0.7] (optional override)
        }
        """
        # Determine target length
        length = params.get('length', '5 tracks')
        if 'track' in length:
            target_count = int(length.split()[0])
        else:
            # Estimate tracks based on duration
            hours = float(length.replace('h', ''))
            target_count = int(hours * 10)  # ~6 min per track average
        
        target_count = max(3, min(60, target_count))
        
        # Get energy curve
        if 'energy_curve' in params and params['energy_curve']:
            energy_curve = params['energy_curve']
        else:
            set_type = params.get('set_type', 'peak_time')
            preset = JOURNEY_PRESETS.get(set_type, JOURNEY_PRESETS['peak_time'])
            energy_curve = preset['curve']
        
        # Interpolate curve to match target count
        energy_targets = self._interpolate_curve(energy_curve, target_count)
        
        # Get vibe weights
        vibe = params.get('vibe', 'balanced')
        vibe_preset = VIBE_PRESETS.get(vibe, VIBE_PRESETS['balanced'])
        weights = {**DEFAULT_SIMILARITY_WEIGHTS, **vibe_preset.get('weights', {})}
        
        # Build the set
        selected = []
        available = list(tracks)
        
        for i, target_energy in enumerate(energy_targets):
            if not available:
                break
            
            # Find best track for this position
            best_track = self._find_best_track(
                available, selected, target_energy, weights, i == 0
            )
            
            if best_track:
                selected.append(best_track)
                available.remove(best_track)
        
        return {
            'tracks': selected,
            'energy_curve': energy_targets,
            'params': params
        }
    
    def _interpolate_curve(self, curve, target_count):
        """Interpolate energy curve to match track count."""
        if len(curve) == target_count:
            return curve
        
        x_old = np.linspace(0, 1, len(curve))
        x_new = np.linspace(0, 1, target_count)
        
        return list(np.interp(x_new, x_old, curve))
    
    def _find_best_track(self, available, selected, target_energy, weights, is_first):
        """Find the best track for a position in the set."""
        candidates = []
        
        for track in available:
            score = 0
            
            # Energy match (0-10 scale, target is 0-1)
            if track.energy is not None:
                energy_match = 1 - abs((track.energy / 10) - target_energy)
                score += energy_match * 2  # Weight energy highly
            
            # Transition quality from previous track
            if selected and not is_first:
                prev_track = selected[-1]
                transition_score = self.engine.compute_similarity(prev_track, track, weights)
                camelot_score = self.engine.camelot_compatibility(prev_track.key, track.key)
                score += transition_score + camelot_score
            
            candidates.append((track, score))
        
        if not candidates:
            return None
        
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[0][0]
    
    def reorder_by_energy(self, tracks, energy_curve):
        """Reorder existing tracks to match an energy curve."""
        if not tracks or not energy_curve:
            return tracks
        
        # Interpolate curve if needed
        if len(energy_curve) != len(tracks):
            energy_curve = self._interpolate_curve(energy_curve, len(tracks))
        
        # Sort tracks by energy
        tracks_by_energy = sorted(tracks, key=lambda t: t.energy or 5)
        
        # Match to curve positions
        result = []
        available = list(tracks_by_energy)
        
        for target_energy in energy_curve:
            target_value = target_energy * 10  # Convert to 0-10 scale
            
            # Find closest available track
            best = min(available, key=lambda t: abs((t.energy or 5) - target_value))
            result.append(best)
            available.remove(best)
        
        return result
    
    def suggest_next_tracks(self, current_set, all_tracks, count=5, direction='maintain'):
        """Suggest next tracks to add to a set."""
        if not current_set:
            # If empty set, return highest-rated tracks
            sorted_tracks = sorted(all_tracks, key=lambda t: t.energy or 5, reverse=True)
            return sorted_tracks[:count]
        
        last_track = current_set[-1]
        candidates = self.engine.find_transition_candidates(
            last_track, all_tracks, direction, limit=count * 2
        )
        
        # Filter out tracks already in set
        set_ids = {t.id for t in current_set}
        filtered = [(t, s) for t, s in candidates if t.id not in set_ids]
        
        return [t for t, s in filtered[:count]]
