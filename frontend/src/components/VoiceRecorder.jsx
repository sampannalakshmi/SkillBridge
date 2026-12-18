import React, { useEffect, useRef, useState } from 'react';
import { AlertCircle, Mic, Square, Trash2, Volume2 } from 'lucide-react';

export default function VoiceRecorder({
  transcript,
  onTranscriptChange,
  durationSeconds,
  onDurationChange,
  onSourceChange,
}) {
  const [recording, setRecording] = useState(false);
  const [audioUrl, setAudioUrl] = useState('');
  const [micError, setMicError] = useState('');
  const [speechSupported, setSpeechSupported] = useState(true);

  const mediaRecorderRef = useRef(null);
  const recognitionRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec || !navigator.mediaDevices?.getUserMedia) {
      setSpeechSupported(false);
      onSourceChange?.('manual_fallback');
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      streamRef.current?.getTracks().forEach((t) => t.stop());
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, []);

  const startRecording = async () => {
    setMicError('');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];

      const recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
        if (audioUrl) URL.revokeObjectURL(audioUrl);
        setAudioUrl(URL.createObjectURL(blob));
        stream.getTracks().forEach((t) => t.stop());
      };
      mediaRecorderRef.current = recorder;
      recorder.start();

      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (SpeechRec) {
        const rec = new SpeechRec();
        rec.continuous = true;
        rec.interimResults = true;
        rec.lang = 'en-US';
        let finalText = transcript ? transcript + ' ' : '';

        rec.onresult = (event) => {
          let interim = '';
          for (let i = event.resultIndex; i < event.results.length; i += 1) {
            const piece = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
              finalText += piece + ' ';
            } else {
              interim += piece;
            }
          }
          onTranscriptChange((finalText + interim).trim());
          onSourceChange?.('browser_speech_api');
        };
        rec.onerror = () => {
          setMicError('Live speech-to-text could not transcribe automatically. Your audio is still recorded locally; you may edit or enter the transcript manually below.');
          onSourceChange?.('manual_fallback');
        };
        recognitionRef.current = rec;
        rec.start();
      } else {
        setSpeechSupported(false);
        onSourceChange?.('manual_fallback');
      }

      onDurationChange(0);
      timerRef.current = setInterval(() => {
        onDurationChange((prev) => prev + 1);
      }, 1000);
      setRecording(true);
    } catch {
      setMicError('Microphone permission was denied or no microphone was detected. Use the manual transcript fallback below.');
      setSpeechSupported(false);
      onSourceChange?.('manual_fallback');
    }
  };

  const stopRecording = () => {
    if (timerRef.current) clearInterval(timerRef.current);
    mediaRecorderRef.current?.stop();
    try {
      recognitionRef.current?.stop();
    } catch {
      // ignore if already stopped
    }
    setRecording(false);
  };

  const deleteRecordingAndTranscript = () => {
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setAudioUrl('');
    onTranscriptChange('');
    onDurationChange(0);
    setMicError('');
  };

  const formatDuration = (sec) => {
    const m = String(Math.floor(sec / 60)).padStart(2, '0');
    const s = String(sec % 60).padStart(2, '0');
    return `${m}:${s}`;
  };

  return (
    <div className="space-y-4">
      {!speechSupported && (
        <div className="rounded-lg bg-amber-50 border border-amber-200 px-3.5 py-2.5 text-xs text-amber-900">
          <strong>Manual Transcript Fallback Active:</strong> Browser speech recognition is unavailable in this browser/environment.
          You can still type or paste your spoken response transcript below for rubric evaluation.
        </div>
      )}

      {micError && (
        <div className="rounded-lg bg-red-50 border border-red-200 px-3.5 py-2.5 text-xs text-red-700 flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{micError}</span>
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          {!recording ? (
            <button type="button" onClick={startRecording} className="btn-primary text-xs sm:text-sm">
              <Mic className="w-4 h-4 text-cyan-300" />
              Start Recording
            </button>
          ) : (
            <button type="button" onClick={stopRecording} className="btn-primary bg-red-600 hover:bg-red-700 text-xs sm:text-sm">
              <Square className="w-4 h-4" />
              Stop Recording
            </button>
          )}

          <div className="flex items-center gap-2 text-sm font-mono font-semibold text-slate-700">
            {recording && <span className="w-2.5 h-2.5 rounded-full bg-red-500 animate-pulse" />}
            <span>{formatDuration(durationSeconds)}</span>
          </div>
        </div>

        {(audioUrl || transcript) && !recording && (
          <button
            type="button"
            onClick={deleteRecordingAndTranscript}
            className="btn-secondary text-xs py-1.5 text-red-600 hover:bg-red-50"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Delete Recording & Transcript
          </button>
        )}
      </div>

      {audioUrl && (
        <div className="rounded-xl border border-slate-200 bg-white p-3.5 flex flex-col sm:flex-row sm:items-center gap-3">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-700 shrink-0">
            <Volume2 className="w-4 h-4 text-indigo-600" />
            Local Audio Playback:
          </div>
          <audio controls src={audioUrl} className="w-full h-9" />
        </div>
      )}

      <div>
        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
          Transcript (Review & Edit Before Submitting)
        </label>
        <textarea
          rows={5}
          className="input-field"
          placeholder="Your speech-to-text transcript appears here automatically when supported, or type your answer manually..."
          value={transcript}
          onChange={(e) => {
            onTranscriptChange(e.target.value);
            onSourceChange?.(speechSupported ? 'edited_transcript' : 'manual_fallback');
          }}
        />
      </div>
    </div>
  );
}
