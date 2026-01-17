#!/usr/bin/env python3
"""
Lightweight Offline Medical Prescription Speech-to-Text
Uses Vosk for offline STT with medical vocabulary biasing
"""

import os
import sys
import json
import wave
import time
import psutil
from vosk import Model, KaldiRecognizer
import pyaudio

class MedicalSTT:
    def __init__(self, model_path="vosk-model-small-en-us-0.15"):
        """Initialize the STT system with medical vocabulary"""
        print("🔧 Initializing Medical STT System...")
        start_time = time.time()
        
        # Measure initial memory
        process = psutil.Process(os.getpid())
        self.initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Load Vosk model
        if not os.path.exists(model_path):
            print(f"⚠️  Model not found at {model_path}")
            print("📥 Download: https://alphacephei.com/vosk/models")
            print("   Recommended: vosk-model-small-en-us-0.15 (39MB)")
            sys.exit(1)
            
        self.model = Model(model_path)
        
        # Medical vocabulary for biasing
        self.medical_vocab = self._create_medical_vocabulary()
        
        # Measure model load time and memory
        self.cold_start_time = time.time() - start_time
        self.loaded_memory = process.memory_info().rss / 1024 / 1024  # MB
        self.model_memory = self.loaded_memory - self.initial_memory
        
        print(f"✅ Model loaded in {self.cold_start_time:.2f}s")
        print(f"💾 Memory usage: {self.model_memory:.1f} MB")
        
    def _create_medical_vocabulary(self):
        """Define medical vocabulary for recognition and post-processing"""
        return {
            # Common medications
            'drugs': [
                'paracetamol', 'amoxicillin', 'ibuprofen', 'metformin',
                'atorvastatin', 'omeprazole', 'azithromycin', 'ciprofloxacin',
                'lisinopril', 'losartan', 'amlodipine', 'aspirin'
            ],
            
            # Units and measurements
            'units': {
                'milligram': 'mg', 'milligrams': 'mg',
                'gram': 'g', 'grams': 'g',
                'milliliter': 'ml', 'milliliters': 'ml',
                'tablet': 'tab', 'tablets': 'tab',
                'capsule': 'cap', 'capsules': 'cap'
            },
            
            # Frequency terms
            'frequency': {
                'once daily': 'once daily',
                'once a day': 'once daily',
                'twice daily': 'twice daily',
                'twice a day': 'twice daily',
                'three times daily': 'thrice daily',
                'thrice daily': 'thrice daily',
                'four times daily': 'four times daily'
            },
            
            # Timing
            'timing': [
                'after food', 'before food', 'with food',
                'after meals', 'before meals', 'with meals',
                'at bedtime', 'in the morning', 'at night'
            ],
            
            # Number words to digits
            'numbers': {
                'zero': '0', 'one': '1', 'two': '2', 'three': '3',
                'four': '4', 'five': '5', 'six': '6', 'seven': '7',
                'eight': '8', 'nine': '9', 'ten': '10',
                'twenty': '20', 'thirty': '30', 'forty': '40',
                'fifty': '50', 'hundred': '100', 'thousand': '1000'
            }
        }
    
    def _post_process_medical(self, text):
        """Apply medical vocabulary corrections and formatting"""
        processed = text.lower()
        
        # Convert number words to digits
        for word, digit in self.medical_vocab['numbers'].items():
            processed = processed.replace(f' {word} ', f' {digit} ')
            
        # Handle compound numbers (e.g., "five hundred" -> "500")
        import re
        processed = re.sub(r'(\d+)\s+hundred', lambda m: str(int(m.group(1)) * 100), processed)
        processed = re.sub(r'(\d+)\s+thousand', lambda m: str(int(m.group(1)) * 1000), processed)
        
        # Replace units
        for word, abbrev in self.medical_vocab['units'].items():
            processed = processed.replace(f' {word}', f' {abbrev}')
            
        # Standardize frequency
        for phrase, standard in self.medical_vocab['frequency'].items():
            processed = processed.replace(phrase, standard)
            
        # Capitalize drug names
        for drug in self.medical_vocab['drugs']:
            pattern = re.compile(r'\b' + drug + r'\b', re.IGNORECASE)
            processed = pattern.sub(drug.capitalize(), processed)
            
        return processed.strip()
    
    def transcribe_file(self, audio_file):
        """Transcribe audio from WAV file"""
        print(f"\n🎤 Transcribing: {audio_file}")
        
        wf = wave.open(audio_file, "rb")
        
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() not in [8000, 16000, 32000, 48000]:
            print("⚠️  Audio must be mono WAV with 16-bit samples at 8-48kHz")
            return None
            
        rec = KaldiRecognizer(self.model, wf.getframerate())
        rec.SetWords(True)
        
        start_time = time.time()
        results = []
        
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                if 'text' in result and result['text']:
                    results.append(result['text'])
        
        # Get final result
        final_result = json.loads(rec.FinalResult())
        if 'text' in final_result and final_result['text']:
            results.append(final_result['text'])
        
        raw_transcript = ' '.join(results)
        processed_transcript = self._post_process_medical(raw_transcript)
        
        processing_time = time.time() - start_time
        
        print(f"⏱️  Processing time: {processing_time:.2f}s")
        print(f"📝 Raw: {raw_transcript}")
        print(f"✨ Processed: {processed_transcript}")
        
        return processed_transcript
    
    def transcribe_microphone(self, duration=5):
        """Record from microphone and transcribe"""
        print(f"\n🎙️  Recording for {duration} seconds...")
        print("   Speak clearly: medication, dosage, frequency")
        
        p = pyaudio.PyAudio()
        stream = p.open(format=pyaudio.paInt16,
                       channels=1,
                       rate=16000,
                       input=True,
                       frames_per_buffer=8000)
        
        rec = KaldiRecognizer(self.model, 16000)
        
        start_time = time.time()
        results = []
        
        try:
            while (time.time() - start_time) < duration:
                data = stream.read(4000, exception_on_overflow=False)
                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    if 'text' in result and result['text']:
                        results.append(result['text'])
                        print(f"   📝 {result['text']}")
        except KeyboardInterrupt:
            print("\n⏹️  Recording stopped")
        finally:
            stream.stop_stream()
            stream.close()
            p.terminate()
        
        # Get final result
        final_result = json.loads(rec.FinalResult())
        if 'text' in final_result and final_result['text']:
            results.append(final_result['text'])
        
        raw_transcript = ' '.join(results)
        processed_transcript = self._post_process_medical(raw_transcript)
        
        print(f"\n📝 Raw: {raw_transcript}")
        print(f"✨ Processed: {processed_transcript}")
        
        return processed_transcript
    
    def print_metrics(self):
        """Display system metrics"""
        model_size = 0
        if os.path.exists("vosk-model-small-en-us-0.15"):
            for root, dirs, files in os.walk("vosk-model-small-en-us-0.15"):
                model_size += sum(os.path.getsize(os.path.join(root, f)) for f in files)
        
        print("\n" + "="*60)
        print("📊 SYSTEM METRICS")
        print("="*60)
        print(f"Model Size:     {model_size/1024/1024:.1f} MB")
        print(f"RAM Usage:      {self.model_memory:.1f} MB")
        print(f"Cold Start:     {self.cold_start_time:.2f} seconds")
        print(f"Mode:           Offline (no internet required)")
        print(f"Medical Terms:  {len(self.medical_vocab['drugs'])}+ drugs")
        print("="*60)

def main():
    """Main entry point"""
    print("="*60)
    print("🏥 MEDICAL PRESCRIPTION STT SYSTEM")
    print("="*60)
    
    # Initialize system
    stt = MedicalSTT()
    
    # Print metrics
    stt.print_metrics()
    
    # Interactive menu
    while True:
        print("\n" + "="*60)
        print("OPTIONS:")
        print("  1. Record from microphone (5 seconds)")
        print("  2. Transcribe WAV file")
        print("  3. Exit")
        print("="*60)
        
        choice = input("\nSelect option (1-5): ").strip()
        
        if choice == '1':
            try:
                stt.transcribe_microphone(duration=5)
            except Exception as e:
                print(f"❌ Error: {e}")
                print("   Make sure microphone is connected")
                
        elif choice == '2':
            file_path = input("Enter WAV file path: ").strip()
            if os.path.exists(file_path):
                stt.transcribe_file(file_path)
            else:
                print(f"❌ File not found: {file_path}")
                
        elif choice == '3':
            print("\n🎬 DEMO MODE")
            print("Expected input: 'Paracetamol five hundred milligrams twice daily after food'")
            print("Processing simulated audio...")
            demo_text = "paracetamol five hundred milligrams twice daily after food"
            processed = stt._post_process_medical(demo_text)
            print(f"📝 Raw: {demo_text}")
            print(f"✨ Processed: {processed}")
            
        elif choice == '4':
            print("\n💊 SUPPORTED MEDICAL TERMS:")
            print("\nMedications:")
            for drug in stt.medical_vocab['drugs']:
                print(f"  • {drug.capitalize()}")
            print("\nUnits:")
            for unit in ['milligram', 'tablet', 'capsule']:
                print(f"  • {unit}")
            print("\nFrequency:")
            print("  • once daily, twice daily, thrice daily")
            print("\nTiming:")
            for timing in stt.medical_vocab['timing'][:5]:
                print(f"  • {timing}")
                
        elif choice == '5':
            print("\n👋 Goodbye!")
            break
        else:
            print("❌ Invalid option")

if __name__ == "__main__":
    main()