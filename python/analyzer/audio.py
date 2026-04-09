"""
STORYTELLER by Unpredictable Sound
Audio analysis engine - extracts sonic characteristics from tracks
"""

import numpy as np
import librosa
import json
from config import SAMPLE_RATE, HOP_LENGTH, N_FFT, N_MELS, CAMELOT_WHEEL


class AudioAnalyzer:
    """Extracts multi-dimensional sonic features from audio files."""
    
    def __init__(self, sr=SAMPLE_RATE, hop_length=HOP_LENGTH):
        self.sr = sr
        self.hop_length = hop_length
        
    def analyze(self, filepath, compute_waveform=True):
        """Full analysis of an audio file. Returns dict of features."""
        try:
            # Load audio
            y, sr = librosa.load(filepath, sr=self.sr, mono=True)
            duration = len(y) / sr
            
            # Extract all features
            features = {
                'duration': duration,
                **self._analyze_tempo_key(y),
                **self._analyze_energy(y),
                **self._analyze_spectral(y),
                **self._analyze_bass(y),
                **self._analyze_rhythm(y),
                **self._analyze_texture(y),
                **self._analyze_structure(y),
                **self._extract_feature_vectors(y),
            }
            
            # Waveform for visualization
            if compute_waveform:
                features['waveform_peaks'] = self._compute_waveform_peaks(y)
            
            return features
            
        except Exception as e:
            print(f"Error analyzing {filepath}: {e}")
            return None
    
    def _analyze_tempo_key(self, y):
        """Extract BPM and musical key."""
        # Tempo
        tempo, _ = librosa.beat.beat_track(y=y, sr=self.sr)
        bpm = float(tempo) if np.isscalar(tempo) else float(tempo[0])
        
        # Key detection using chroma
        chroma = librosa.feature.chroma_cqt(y=y, sr=self.sr)
        chroma_mean = np.mean(chroma, axis=1)
        
        # Krumhansl-Schmuckler key profiles
        major_profile = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
        minor_profile = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
        
        major_corrs = [np.corrcoef(np.roll(chroma_mean, i), major_profile)[0, 1] for i in range(12)]
        minor_corrs = [np.corrcoef(np.roll(chroma_mean, i), minor_profile)[0, 1] for i in range(12)]
        
        pitch_names = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B']
        
        max_major = max(major_corrs)
        max_minor = max(minor_corrs)
        
        if max_major > max_minor:
            key_idx = major_corrs.index(max_major)
            key_name = pitch_names[key_idx]
            confidence = max_major
        else:
            key_idx = minor_corrs.index(max_minor)
            key_name = pitch_names[key_idx] + 'm'
            confidence = max_minor
        
        camelot = CAMELOT_WHEEL.get(key_name, '1A')
        
        return {
            'bpm': bpm,
            'key': camelot,
            'key_confidence': float(confidence)
        }
    
    def _analyze_energy(self, y):
        """Analyze energy characteristics."""
        rms = librosa.feature.rms(y=y, hop_length=self.hop_length)[0]
        
        energy = float(np.mean(rms))
        energy_variance = float(np.var(rms))
        loudness_db = float(librosa.amplitude_to_db(np.array([energy]))[0])
        
        # Normalize energy to 0-10 scale
        energy_normalized = min(10, max(0, (loudness_db + 40) / 4))
        
        return {
            'energy': energy_normalized,
            'energy_variance': energy_variance,
            'loudness_db': loudness_db
        }
    
    def _analyze_spectral(self, y):
        """Analyze spectral characteristics (brightness, warmth, etc.)."""
        # Spectral centroid = brightness
        centroid = librosa.feature.spectral_centroid(y=y, sr=self.sr, hop_length=self.hop_length)[0]
        brightness = float(np.mean(centroid)) / 5000  # Normalize
        
        # Spectral rolloff for presence
        rolloff = librosa.feature.spectral_rolloff(y=y, sr=self.sr, hop_length=self.hop_length)[0]
        presence = float(np.mean(rolloff)) / self.sr
        
        # Mel spectrogram for warmth/darkness
        mel = librosa.feature.melspectrogram(y=y, sr=self.sr, n_mels=N_MELS)
        mel_db = librosa.power_to_db(mel, ref=np.max)
        
        # Low frequencies = warmth
        warmth = float(np.mean(mel_db[:N_MELS//4]))
        warmth = (warmth + 80) / 80  # Normalize
        
        # High frequencies absent = darkness
        darkness = 1 - float(np.mean(mel_db[3*N_MELS//4:])) / float(np.mean(mel_db))
        darkness = max(0, min(1, darkness))
        
        return {
            'brightness': min(1, brightness),
            'warmth': max(0, min(1, warmth)),
            'darkness': darkness,
            'presence': presence
        }
    
    def _analyze_bass(self, y):
        """Analyze bass characteristics."""
        # Low-pass filter for bass
        y_bass = librosa.effects.preemphasis(y, coef=-0.97)
        
        # Sub-bass (20-80 Hz)
        stft = np.abs(librosa.stft(y, n_fft=N_FFT))
        freqs = librosa.fft_frequencies(sr=self.sr, n_fft=N_FFT)
        
        sub_mask = (freqs >= 20) & (freqs <= 80)
        bass_mask = (freqs >= 80) & (freqs <= 200)
        
        sub_bass = float(np.mean(stft[sub_mask])) if np.any(sub_mask) else 0
        bass_mid = float(np.mean(stft[bass_mask])) if np.any(bass_mask) else 0
        
        # Bass weight (overall low-end presence)
        bass_weight = (sub_bass + bass_mid) / 2
        bass_weight = min(1, bass_weight / 0.1)  # Normalize
        
        # Bass texture (variation in bass)
        bass_texture = float(np.std(stft[sub_mask | bass_mask]))
        bass_texture = min(1, bass_texture / 0.05)
        
        # Bass movement (how much bass changes over time)
        bass_over_time = np.mean(stft[sub_mask | bass_mask], axis=0)
        bass_movement = float(np.std(bass_over_time))
        bass_movement = min(1, bass_movement / 0.02)
        
        return {
            'sub_bass': min(1, sub_bass / 0.1),
            'bass_weight': bass_weight,
            'bass_texture': bass_texture,
            'bass_movement': bass_movement
        }
    
    def _analyze_rhythm(self, y):
        """Analyze rhythmic characteristics."""
        # Onset strength for percussion density
        onset_env = librosa.onset.onset_strength(y=y, sr=self.sr, hop_length=self.hop_length)
        percussion_density = float(np.mean(onset_env))
        percussion_density = min(1, percussion_density / 2)
        
        # Harmonic-percussive separation
        y_harmonic, y_percussive = librosa.effects.hpss(y)
        
        harm_energy = float(np.mean(np.abs(y_harmonic)))
        perc_energy = float(np.mean(np.abs(y_percussive)))
        
        total = harm_energy + perc_energy
        harmonic_ratio = harm_energy / total if total > 0 else 0.5
        
        # Groove strength (beat regularity)
        tempo, beats = librosa.beat.beat_track(y=y, sr=self.sr)
        if len(beats) > 1:
            beat_intervals = np.diff(beats)
            groove_strength = 1 - float(np.std(beat_intervals) / np.mean(beat_intervals))
            groove_strength = max(0, min(1, groove_strength))
        else:
            groove_strength = 0.5
        
        # Swing detection
        if len(beats) > 2:
            even_beats = beat_intervals[::2] if len(beat_intervals) > 1 else beat_intervals
            odd_beats = beat_intervals[1::2] if len(beat_intervals) > 1 else beat_intervals
            if len(even_beats) > 0 and len(odd_beats) > 0:
                swing = abs(np.mean(even_beats) - np.mean(odd_beats))
                groove_swing = min(1, swing / 5)
            else:
                groove_swing = 0
        else:
            groove_swing = 0
        
        return {
            'percussion_density': percussion_density,
            'harmonic_ratio': harmonic_ratio,
            'groove_strength': groove_strength,
            'groove_swing': float(groove_swing)
        }
    
    def _analyze_texture(self, y):
        """Analyze textural characteristics."""
        # Spectral flatness = atmosphere (how "noisy" vs tonal)
        flatness = librosa.feature.spectral_flatness(y=y, hop_length=self.hop_length)[0]
        atmosphere = 1 - float(np.mean(flatness))  # Higher = more atmospheric
        
        # Spectral bandwidth = density
        bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=self.sr, hop_length=self.hop_length)[0]
        density = float(np.mean(bandwidth)) / 3000
        density = min(1, density)
        
        # Spectral flux = movement
        onset_env = librosa.onset.onset_strength(y=y, sr=self.sr)
        movement = float(np.mean(onset_env))
        movement = min(1, movement / 1.5)
        
        # Zero crossing rate can indicate tension
        zcr = librosa.feature.zero_crossing_rate(y, hop_length=self.hop_length)[0]
        tension = float(np.mean(zcr))
        tension = min(1, tension * 5)
        
        return {
            'atmosphere': atmosphere,
            'density': density,
            'movement': movement,
            'tension': tension
        }
    
    def _analyze_structure(self, y):
        """Analyze structural elements (breakdowns, drops, etc.)."""
        # RMS energy over time
        rms = librosa.feature.rms(y=y, hop_length=self.hop_length)[0]
        
        # Find significant energy drops (potential breakdowns)
        rms_smooth = np.convolve(rms, np.ones(50)/50, mode='same')
        threshold = np.mean(rms_smooth) * 0.5
        
        below_threshold = rms_smooth < threshold
        has_breakdown = bool(np.any(below_threshold))
        
        # Find breakdown position
        if has_breakdown:
            breakdown_frames = np.where(below_threshold)[0]
            breakdown_position = float(breakdown_frames[len(breakdown_frames)//2]) / len(rms)
        else:
            breakdown_position = None
        
        # Drop intensity (max energy spike)
        energy_diff = np.diff(rms_smooth)
        drop_intensity = float(np.max(energy_diff)) if len(energy_diff) > 0 else 0
        drop_intensity = min(1, drop_intensity / 0.1)
        
        # Count buildups (sustained energy increases)
        positive_runs = np.split(energy_diff, np.where(energy_diff <= 0)[0])
        buildup_count = len([r for r in positive_runs if len(r) > 20])
        
        return {
            'has_breakdown': has_breakdown,
            'breakdown_position': breakdown_position,
            'drop_intensity': drop_intensity,
            'buildup_count': buildup_count
        }
    
    def _extract_feature_vectors(self, y):
        """Extract feature vectors for similarity matching."""
        # MFCCs
        mfcc = librosa.feature.mfcc(y=y, sr=self.sr, n_mfcc=20)
        mfcc_mean = np.mean(mfcc, axis=1).tolist()
        
        # Chroma
        chroma = librosa.feature.chroma_cqt(y=y, sr=self.sr)
        chroma_mean = np.mean(chroma, axis=1).tolist()
        
        # Spectral contrast
        contrast = librosa.feature.spectral_contrast(y=y, sr=self.sr)
        contrast_mean = np.mean(contrast, axis=1).tolist()
        
        return {
            'mfcc_mean': json.dumps(mfcc_mean),
            'chroma_mean': json.dumps(chroma_mean),
            'spectral_contrast': json.dumps(contrast_mean)
        }
    
    def _compute_waveform_peaks(self, y, num_peaks=200):
        """Compute waveform peaks for visualization."""
        # Downsample to num_peaks
        chunk_size = len(y) // num_peaks
        if chunk_size == 0:
            return json.dumps([0] * num_peaks)
        
        peaks = []
        for i in range(num_peaks):
            start = i * chunk_size
            end = start + chunk_size
            chunk = y[start:end]
            peak = float(np.max(np.abs(chunk)))
            peaks.append(round(peak, 4))
        
        return json.dumps(peaks)
