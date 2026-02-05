import random
from dataclasses import dataclass
from typing import List

@dataclass
class VoiceMetadata:
    duration_ms: int
    waveform: List[int]
    file_size_bytes: int

class VoiceMetadataGenerator:
    """
    Generates realistic metadata for 'fake' voice notes to make them appear native.
    """
    
    def generate_metadata(self, text_length: int) -> VoiceMetadata:
        """
        Estimates voice note properties based on text length.
        """
        # Approx 150 words per minute ~ 2.5 words per second
        # Approx 5 chars per word ~ 12 chars per second?
        estimated_seconds = max(2, int(text_length / 12))
        
        # Add random variance (some people speak slowly)
        variance = random.uniform(0.9, 1.3)
        duration_seconds = int(estimated_seconds * variance)
        
        duration_ms = duration_seconds * 1000
        
        # Generate fake waveform data (amplitude points)
        # Usually list of integers 0-100 or normalized floats
        num_points = 30 # standard simplified waveform length
        waveform = [random.randint(10, 90) for _ in range(num_points)]
        
        # Approx MP3/Opus size for voice: ~4KB per second?
        file_size = duration_seconds * 4096
        
        return VoiceMetadata(
            duration_ms=duration_ms,
            waveform=waveform,
            file_size_bytes=file_size
        )
