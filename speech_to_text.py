#!/usr/bin/env python3
"""
Speech-to-Text Transcription Tool
----------------------------------
Converts audio recordings into text using the SpeechRecognition library.

Usage:
    python speech_to_text.py audio.wav
    python speech_to_text.py audio.mp3 -o transcript.txt
    python speech_to_text.py meeting.wav --chunked -e sphinx
"""

import argparse
import os
import sys

import speech_recognition as sr
from pydub import AudioSegment

SUPPORTED_FORMATS = {".wav", ".aiff", ".aif", ".flac", ".mp3", ".m4a", ".ogg"}


def convert_to_wav(audio_path):
    """Convert audio file to WAV if needed. Returns (wav_path, is_temp_file)."""
    ext = os.path.splitext(audio_path)[1].lower()
    if ext == ".wav":
        return audio_path, False

    if ext not in SUPPORTED_FORMATS:
        print(f"Warning: '{ext}' is untested, attempting conversion anyway.", file=sys.stderr)

    audio = AudioSegment.from_file(audio_path)
    wav_path = os.path.splitext(audio_path)[0] + "_converted.wav"
    audio.export(wav_path, format="wav")
    return wav_path, True


def transcribe_segment(recognizer, audio_data, engine, language):
    """Run recognition on a single AudioData object."""
    try:
        if engine == "google":
            return recognizer.recognize_google(audio_data, language=language)
        elif engine == "sphinx":
            return recognizer.recognize_sphinx(audio_data, language=language)
        else:
            raise ValueError(f"Unknown engine: {engine}")
    except sr.UnknownValueError:
        return "[inaudible]"
    except sr.RequestError as e:
        return f"[recognition service error: {e}]"


def transcribe_audio(audio_path, engine="google", language="en-US"):
    """Transcribe a whole audio file in one pass (best for short clips)."""
    recognizer = sr.Recognizer()
    wav_path, is_temp = convert_to_wav(audio_path)

    try:
        with sr.AudioFile(wav_path) as source:
            recognizer.adjust_for_ambient_noise(source)
            audio_data = recognizer.record(source)
        return transcribe_segment(recognizer, audio_data, engine, language)
    finally:
        if is_temp and os.path.exists(wav_path):
            os.remove(wav_path)


def transcribe_in_chunks(audio_path, engine="google", language="en-US", chunk_length_ms=30000):
    """Transcribe a long audio file by splitting it into chunks first."""
    recognizer = sr.Recognizer()
    wav_path, is_temp = convert_to_wav(audio_path)
    full_text = []

    try:
        audio = AudioSegment.from_wav(wav_path)
        total_chunks = max(1, (len(audio) + chunk_length_ms - 1) // chunk_length_ms)

        for idx, start in enumerate(range(0, len(audio), chunk_length_ms), start=1):
            chunk = audio[start:start + chunk_length_ms]
            chunk_path = f"_chunk_temp_{idx}.wav"
            chunk.export(chunk_path, format="wav")

            try:
                with sr.AudioFile(chunk_path) as source:
                    audio_data = recognizer.record(source)
                text = transcribe_segment(recognizer, audio_data, engine, language)
                full_text.append(text)
                print(f"  chunk {idx}/{total_chunks} done", file=sys.stderr)
            finally:
                os.remove(chunk_path)

        return " ".join(full_text)
    finally:
        if is_temp and os.path.exists(wav_path):
            os.remove(wav_path)


def main():
    parser = argparse.ArgumentParser(description="Convert audio recordings into text.")
    parser.add_argument("audio_files", nargs="+", help="Path(s) to audio file(s) to transcribe")
    parser.add_argument("-o", "--output", help="Write transcript(s) to this text file instead of stdout")
    parser.add_argument(
        "-e", "--engine", choices=["google", "sphinx"], default="google",
        help="Recognition engine. 'google' is free but needs internet; "
             "'sphinx' runs fully offline (requires pocketsphinx, English only, lower accuracy).",
    )
    parser.add_argument("-l", "--language", default="en-US", help="Language code, e.g. en-US, es-ES, fr-FR")
    parser.add_argument(
        "--chunked", action="store_true",
        help="Split audio into 30s chunks before transcribing. Recommended for recordings over ~1 minute.",
    )
    args = parser.parse_args()

    results = []
    for audio_path in args.audio_files:
        if not os.path.exists(audio_path):
            print(f"File not found: {audio_path}", file=sys.stderr)
            continue

        print(f"Transcribing: {audio_path} (engine={args.engine})", file=sys.stderr)
        if args.chunked:
            text = transcribe_in_chunks(audio_path, engine=args.engine, language=args.language)
        else:
            text = transcribe_audio(audio_path, engine=args.engine, language=args.language)

        results.append(f"=== {os.path.basename(audio_path)} ===\n{text}\n")

    output_text = "\n".join(results)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output_text)
        print(f"Saved transcript to: {args.output}", file=sys.stderr)
    else:
        print(output_text)


if __name__ == "__main__":
    main()
