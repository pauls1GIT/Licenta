import { useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Mic, MicOff, PhoneOff, Volume2 } from "lucide-react";
import { OpenAPI } from "@/api/core/OpenAPI";

type SpeakingMessage = {
    id: string;
    role: "user" | "assistant" | "system";
    text: string;
};

type StartResponse = {
    session_id: string;
    language: string;
    scenario: string;
    difficulty: string;
    voice: string;
    instructions: string;
    sdp_endpoint: string;
};

const API_BASE = OpenAPI.BASE || "";

function authHeaders(extra?: Record<string, string>) {
    const token = typeof OpenAPI.TOKEN === "string" ? OpenAPI.TOKEN : "";
    return {
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(extra || {}),
    };
}

export default function Speaking() {
    const [language, setLanguage] = useState("romanian");
    const [scenario, setScenario] = useState("hotel");
    const [difficulty, setDifficulty] = useState("easy");
    const [voice, setVoice] = useState("marin");
    const [session, setSession] = useState<StartResponse | null>(null);
    const [status, setStatus] = useState("Not connected");
    const [muted, setMuted] = useState(false);
    const [messages, setMessages] = useState<SpeakingMessage[]>([]);
    const [error, setError] = useState("");

    const pcRef = useRef<RTCPeerConnection | null>(null);
    const dcRef = useRef<RTCDataChannel | null>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const audioRef = useRef<HTMLAudioElement | null>(null);
    const sessionIdRef = useRef<string | null>(null);

    const addMessage = (role: SpeakingMessage["role"], text: string) => {
        const trimmed = text.trim();
        if (!trimmed) return;
        setMessages((prev) => [...prev, { id: crypto.randomUUID(), role, text: trimmed }]);
    };

    const logTurn = async (role: "user" | "assistant", transcript: string) => {
        const sessionId = sessionIdRef.current;
        if (!sessionId || !transcript.trim()) return;
        try {
            await fetch(`/api/speaking/realtime/turn`, {
                method: "POST",
                headers: authHeaders({ "Content-Type": "application/json" }),
                body: JSON.stringify({ session_id: sessionId, role, transcript }),
            });
        } catch {
            // logging is non-critical for the live call
        }
    };

    const handleRealtimeEvent = (raw: MessageEvent) => {
        try {
            const event = JSON.parse(raw.data);
            const type = String(event.type || "");

            if (type === "conversation.item.input_audio_transcription.completed") {
                const transcript = String(event.transcript || "");
                addMessage("user", transcript);
                void logTurn("user", transcript);
            }

            if (type === "response.audio_transcript.done" || type === "response.output_text.done") {
                const transcript = String(event.transcript || event.text || "");
                addMessage("assistant", transcript);
                void logTurn("assistant", transcript);
            }

            if (type === "error") {
                setError(event.error?.message || "Realtime API error");
            }
        } catch {
            // Ignore non-JSON events
        }
    };

    const startSession = async () => {
        setError("");
        setMessages([]);
        setStatus("Creating speaking session...");

        try {
            const startRes = await fetch(`${API_BASE}/api/speaking/realtime/start`, {
                method: "POST",
                headers: authHeaders({ "Content-Type": "application/json" }),
                body: JSON.stringify({ language, scenario, difficulty, voice }),
            });
            if (!startRes.ok) throw new Error(await startRes.text());
            const startData: StartResponse = await startRes.json();
            setSession(startData);
            sessionIdRef.current = startData.session_id;
            addMessage("system", `Session started: ${startData.language}, ${startData.scenario}, ${startData.difficulty}`);

            setStatus("Requesting microphone...");
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            streamRef.current = stream;

            const pc = new RTCPeerConnection();
            pcRef.current = pc;

            if (!audioRef.current) {
                audioRef.current = document.createElement("audio");
                audioRef.current.autoplay = true;
            }

            pc.ontrack = (event) => {
                if (audioRef.current) audioRef.current.srcObject = event.streams[0];
            };

            stream.getAudioTracks().forEach((track) => pc.addTrack(track, stream));

            const dc = pc.createDataChannel("oai-events");
            dcRef.current = dc;
            dc.onmessage = handleRealtimeEvent;
            dc.onopen = () => {
                setStatus("Connected. Speak naturally.");
                dc.send(JSON.stringify({
                    type: "response.create",
                    response: {
                        modalities: ["audio", "text"],
                        instructions: "Start the speaking practice now with a short intro and one short first question.",
                    },
                }));
            };
            dc.onerror = () => setError("Realtime data channel error");

            const offer = await pc.createOffer();
            await pc.setLocalDescription(offer);

            const sdpRes = await fetch(`${API_BASE}${startData.sdp_endpoint}`, {
                method: "POST",
                headers: authHeaders({ "Content-Type": "application/sdp" }),
                body: offer.sdp || "",
            });
            if (!sdpRes.ok) throw new Error(await sdpRes.text());

            const answerSdp = await sdpRes.text();
            await pc.setRemoteDescription({ type: "answer", sdp: answerSdp });
        } catch (e: unknown) {
            setStatus("Not connected");
            setError(e instanceof Error ? e.message : "Failed to start speaking session");
            cleanupLocalMedia();
        }
    };

    const cleanupLocalMedia = () => {
        dcRef.current?.close();
        pcRef.current?.close();
        streamRef.current?.getTracks().forEach((track) => track.stop());
        dcRef.current = null;
        pcRef.current = null;
        streamRef.current = null;
        sessionIdRef.current = null;
    };

    const endSession = async () => {
        cleanupLocalMedia();
        setStatus("Ended");
        if (session) {
            try {
                await fetch(`${API_BASE}/api/speaking/realtime/end`, {
                    method: "POST",
                    headers: authHeaders({ "Content-Type": "application/json" }),
                    body: JSON.stringify({ session_id: session.session_id }),
                });
            } catch {
                // ignore end errors in UI
            }
        }
    };

    const toggleMute = () => {
        const next = !muted;
        setMuted(next);
        streamRef.current?.getAudioTracks().forEach((track) => {
            track.enabled = !next;
        });
    };

    const connected = !!pcRef.current;

    return (
        <div className="page speaking-page">
            <div className="page__container">
                <header className="page__header">
                    <p className="page__eyebrow">Audio practice</p>
                    <h1 className="page__title">Speaking</h1>
                    <p className="page__subtitle">
                        Real-time microphone conversation with AI audio feedback, corrections, and follow-up questions.
                    </p>
                </header>

                <section className="page__card speaking-card">
                    <div className="speaking-controls">
                        <label>
                            Language
                            <select value={language} onChange={(e) => setLanguage(e.target.value)} disabled={connected}>
                                <option value="romanian">Romanian</option>
                                <option value="dutch">Dutch</option>
                            </select>
                        </label>

                        <label>
                            Scenario
                            <select value={scenario} onChange={(e) => setScenario(e.target.value)} disabled={connected}>
                                <option value="hotel">Hotel</option>
                                <option value="restaurant">Restaurant</option>
                                <option value="airport">Airport</option>
                                <option value="casual_intro">Casual intro</option>
                            </select>
                        </label>

                        <label>
                            Difficulty
                            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} disabled={connected}>
                                <option value="easy">Easy</option>
                                <option value="medium">Medium</option>
                                <option value="hard">Hard</option>
                            </select>
                        </label>

                        <label>
                            Voice
                            <select value={voice} onChange={(e) => setVoice(e.target.value)} disabled={connected}>
                                <option value="marin">Marin</option>
                                <option value="cedar">Cedar</option>
                                <option value="verse">Verse</option>
                                <option value="alloy">Alloy</option>
                            </select>
                        </label>
                    </div>

                    <div className="speaking-actions">
                        {!connected ? (
                            <button className="speaking-primary" onClick={startSession}>
                                <Mic size={18} /> Start live speaking
                            </button>
                        ) : (
                            <>
                                <button className="speaking-secondary" onClick={toggleMute}>
                                    {muted ? <MicOff size={18} /> : <Mic size={18} />}
                                    {muted ? "Unmute" : "Mute"}
                                </button>
                                <button className="speaking-danger" onClick={endSession}>
                                    <PhoneOff size={18} /> End session
                                </button>
                            </>
                        )}
                    </div>

                    <div className="speaking-status">
                        <Volume2 size={16} /> {status}
                    </div>

                    {error && <div className="speaking-error">{error}</div>}
                </section>

                <section className="page__section speaking-transcript-section">
                    <h2 className="page__section-title">Conversation transcript</h2>
                    {messages.length === 0 ? (
                        <div className="page__empty">Start a session and allow microphone access.</div>
                    ) : (
                        <div className="speaking-transcript">
                            {messages.map((message) => (
                                <div key={message.id} className={`speaking-message speaking-message--${message.role}`}>
                                    <span>{message.role}</span>
                                    <div className="speaking-message__text markdown-inline">
                                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.text}</ReactMarkdown>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </section>
            </div>
        </div>
    );
}
