// SentenceAnalyzer.tsx
//
// Migration notes:
//   - `language` / `languages` removed from local state. They now come from
//     useConfigStore (same store used by Challenge and Learn) — one shared
//     /api/config fetch, one shared language selection across the whole app.
//   - `data: SentenceData` moved to useAnalysisStore so the visualisation
//     survives the user navigating away and back without re-analysing.
//   - `inputText`, `loading`, `error` stay as useState — ephemeral form state.
//   - `tokenBoxes`, `hoveredPhraseId` stay as useState — DOM-derived / hover.
//   - `collapsedPhraseIds` inside PhraseDiagram stays as useState — it resets
//     on every new `phrases` prop via useEffect, so no cross-component value.

import {
    useEffect,
    useLayoutEffect,
    useMemo,
    useRef,
    useState,
    type CSSProperties,
} from "react";
import { PracticeService } from "@/api";
import { useConfigStore }   from "@/stores/configStore";
import { useAnalysisStore, type SentenceData } from "@/stores/analysisStore";


// ---- Layout constants ----------------------------------------------------------
const TOKEN_ANCHOR_Y = 10;
const LANE_START_Y = 28;
const LANE_GAP = 76;
const ARC_R = 16;

const DOT_R = 5.5;
const DOT_HALO_R = 9;

const LABEL_H = 30;
const LABEL_PAD_X = 14;
const LABEL_TOP_GAP = 12;
const LABEL_CONNECTOR_GAP = 7;

const ARC_STROKE_W = 2.25;
const ARC_HALO_W = 7;

const PHRASE_SIDE_INSET = 10;
const MIN_SINGLE_SPAN = 40;

const HIDDEN_PHRASE_LABELS = new Set(["sentence"]);

// ---- Color system --------------------------------------------------------------
const COLOR_MAP = {
    noun:         "#6B4226",
    verb:         "#3D9970",
    adjective:    "#C1666B",
    adverb:       "#E07A5F",
    determiner:   "#2E86AB",
    preposition:  "#2E86AB",
    pronoun:      "#6B4226",
    punctuation:  "#BDBDBD",

    "noun phrase":  "#6B4226",
    "subj. phrase": "#b5561c",
    "verb phrase":  "#F05D4E",
    "prep. phrase": "#2E86AB",
    sentence:       "#C1666B",
} as const;

const FALLBACK_COLOR = "#A89F96";

const LEGEND_ITEMS = [
    { label: "Noun",        key: "noun" },
    { label: "Verb",        key: "verb" },
    { label: "Adjective",   key: "adjective" },
    { label: "Adverb",      key: "adverb" },
    { label: "Determiner",  key: "determiner" },
    { label: "Preposition", key: "preposition" },
] as const;

// ---- Types --------------------------------------------------------------------
type Token = {
    id:     number;
    word:   string;
    lemma?: string;
    tr:     string;
    pos:    string;
    col:    string;
};

type Phrase = {
    id:    string;
    label: string;
    tids:  number[];
    level: number;
};

type TokenCardProps = {
    token:            Token;
    refCb:            (el: HTMLDivElement | null) => void;
    isHighlighted:    boolean;
    isDimmed:         boolean;
    phraseHoverColor: string | null;
};

type TokenBox = {
    left:   number;
    right:  number;
    center: number;
    width:  number;
};

type PhraseDiagramProps = {
    tokenBoxes:      TokenBox[];
    phrases:         Phrase[];
    hoveredPhraseId: string | null;
    onPhraseHover:   (phraseId: string | null) => void;
};

type CssVars = CSSProperties & Record<`--${string}`, string>;

type PhraseGeometry = {
    phrase:        Phrase;
    x1:            number;
    x2:            number;
    y:             number;
    midX:          number;
    color:         string;
    labelWidth:    number;
    labelText:     string;
    isCollapsed:   boolean;
    isCollapsible: boolean;
    displayLevel:  number;
};

type PhraseBounds = {
    minTid: number;
    maxTid: number;
    span:   number;
};

type PhraseTree = {
    childrenById: Map<string, string[]>;
    parentById:   Map<string, string | null>;
};

// ---- API ----------------------------------------------------------------------
async function analyzeSentence(language: string, text: string): Promise<SentenceData> {
    const json = await PracticeService.sentenceAnalyzerApiSentenceAnalyzerPost({ language, text });
    return JSON.parse(json.analysis) as SentenceData;
}

// ---- Helpers ------------------------------------------------------------------
function normalizeColorKey(value: string): string {
    return value.trim().toLowerCase();
}

function resolveColor(keyOrLabel: string): string {
    return COLOR_MAP[normalizeColorKey(keyOrLabel) as keyof typeof COLOR_MAP] ?? FALLBACK_COLOR;
}

function withAlpha(hex: string, alpha: number): string {
    const normalized = hex.replace("#", "");
    const fullHex =
        normalized.length === 3
            ? normalized.split("").map((char) => char + char).join("")
            : normalized;

    const r = parseInt(fullHex.slice(0, 2), 16);
    const g = parseInt(fullHex.slice(2, 4), 16);
    const b = parseInt(fullHex.slice(4, 6), 16);

    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function mixWithWhite(hex: string, amount: number): string {
    const normalized = hex.replace("#", "");
    const fullHex =
        normalized.length === 3
            ? normalized.split("").map((char) => char + char).join("")
            : normalized;

    const r = parseInt(fullHex.slice(0, 2), 16);
    const g = parseInt(fullHex.slice(2, 4), 16);
    const b = parseInt(fullHex.slice(4, 6), 16);

    const mix = (channel: number) =>
        Math.round(channel + (255 - channel) * amount);

    return `rgb(${mix(r)}, ${mix(g)}, ${mix(b)})`;
}

function getLabelWidth(label: string): number {
    return label.length * 7.1 + LABEL_PAD_X * 2;
}

function getPhraseY(displayLevel: number): number {
    return LANE_START_Y + displayLevel * LANE_GAP;
}

function getRenderablePhrases(phrases: Phrase[]): Phrase[] {
    const filtered = phrases.filter(
        (phrase) => !HIDDEN_PHRASE_LABELS.has(normalizeColorKey(phrase.label))
    );
    return filtered.length > 0 ? filtered : phrases;
}

function getPhraseBounds(phrase: Phrase): PhraseBounds {
    const minTid = Math.min(...phrase.tids);
    const maxTid = Math.max(...phrase.tids);
    return { minTid, maxTid, span: maxTid - minTid };
}

function getPhraseSpan(phrase: Phrase): number {
    return Math.max(...phrase.tids) - Math.min(...phrase.tids);
}

function containsPhrase(
    parent: Phrase,
    child: Phrase,
    boundsMap: Map<string, PhraseBounds>
): boolean {
    if (parent.id === child.id) return false;
    if (parent.level <= child.level) return false;

    const parentBounds = boundsMap.get(parent.id);
    const childBounds  = boundsMap.get(child.id);
    if (!parentBounds || !childBounds) return false;

    const fullyContains =
        parentBounds.minTid <= childBounds.minTid && parentBounds.maxTid >= childBounds.maxTid;
    if (!fullyContains) return false;

    const sameSpan =
        parentBounds.minTid === childBounds.minTid && parentBounds.maxTid === childBounds.maxTid;
    return sameSpan ? parent.level > child.level : true;
}

function buildPhraseTree(phrases: Phrase[]): PhraseTree {
    const boundsMap = new Map<string, PhraseBounds>(
        phrases.map((phrase) => [phrase.id, getPhraseBounds(phrase)])
    );

    const childrenById = new Map<string, string[]>();
    const parentById   = new Map<string, string | null>();

    for (const phrase of phrases) {
        childrenById.set(phrase.id, []);
        parentById.set(phrase.id, null);
    }

    for (const child of phrases) {
        const parentCandidates = phrases
            .filter((candidate) => containsPhrase(candidate, child, boundsMap))
            .sort((a, b) => {
                const aBounds = boundsMap.get(a.id)!;
                const bBounds = boundsMap.get(b.id)!;
                if (aBounds.span !== bBounds.span) return aBounds.span - bBounds.span;
                if (a.level !== b.level) return a.level - b.level;
                return a.id.localeCompare(b.id);
            });

        const parent = parentCandidates[0] ?? null;
        if (parent) {
            parentById.set(child.id, parent.id);
            childrenById.get(parent.id)?.push(child.id);
        }
    }

    return { childrenById, parentById };
}

function getVisiblePhrases(
    phrases: Phrase[],
    collapsedPhraseIds: Set<string>,
    parentById: Map<string, string | null>
): Phrase[] {
    return phrases.filter((phrase) => {
        let currentParentId = parentById.get(phrase.id) ?? null;
        while (currentParentId) {
            if (collapsedPhraseIds.has(currentParentId)) return false;
            currentParentId = parentById.get(currentParentId) ?? null;
        }
        return true;
    });
}

function buildVisibleDisplayLevels(
    visiblePhrases: Phrase[],
    childrenById: Map<string, string[]>
): Map<string, number> {
    const visibleIds = new Set(visiblePhrases.map((phrase) => phrase.id));
    const memo = new Map<string, number>();

    const computeLevel = (phraseId: string): number => {
        const cached = memo.get(phraseId);
        if (cached !== undefined) return cached;

        const visibleChildren = (childrenById.get(phraseId) ?? []).filter((childId) =>
            visibleIds.has(childId)
        );

        const level =
            visibleChildren.length === 0
                ? 0
                : Math.max(...visibleChildren.map((childId) => computeLevel(childId))) + 1;

        memo.set(phraseId, level);
        return level;
    };

    for (const phrase of visiblePhrases) computeLevel(phrase.id);
    return memo;
}

function getPhraseDisplayLabel(
    phrase: Phrase,
    isCollapsed: boolean,
    isCollapsible: boolean
): string {
    if (!isCollapsible) return phrase.label;
    return `${isCollapsed ? "+ " : "− "}${phrase.label}`;
}

function buildPhraseGeometry(
    phrase: Phrase,
    tokenBoxes: TokenBox[],
    displayLevel: number,
    labelText: string,
    isCollapsed: boolean,
    isCollapsible: boolean
): PhraseGeometry {
    const minTid = Math.min(...phrase.tids);
    const maxTid = Math.max(...phrase.tids);

    const first = tokenBoxes[minTid];
    const last  = tokenBoxes[maxTid];

    const insetLeft  = Math.min(PHRASE_SIDE_INSET, Math.max(6, first.width * 0.18));
    const insetRight = Math.min(PHRASE_SIDE_INSET, Math.max(6, last.width * 0.18));

    let x1 = first.left + insetLeft;
    let x2 = last.right - insetRight;

    if (x2 - x1 < MIN_SINGLE_SPAN) {
        const mid = (first.center + last.center) / 2;
        x1 = mid - MIN_SINGLE_SPAN / 2;
        x2 = mid + MIN_SINGLE_SPAN / 2;
    }

    const y          = getPhraseY(displayLevel);
    const midX       = (x1 + x2) / 2;
    const color      = resolveColor(phrase.label);
    const labelWidth = getLabelWidth(labelText);

    return { phrase, x1, x2, y, midX, color, labelWidth, labelText, isCollapsed, isCollapsible, displayLevel };
}

function getCompactPhrasePath(x1: number, x2: number, y: number): string {
    const span   = x2 - x1;
    const radius = Math.min(ARC_R, Math.max(10, span / 5));

    if (span <= radius * 2 + 8) {
        const mid  = (x1 + x2) / 2;
        const half = Math.max(14, span / 2);
        return [
            `M${mid - half} ${TOKEN_ANCHOR_Y}`,
            `L${mid - half} ${y - radius}`,
            `Q${mid - half} ${y} ${mid} ${y}`,
            `Q${mid + half} ${y} ${mid + half} ${y - radius}`,
            `L${mid + half} ${TOKEN_ANCHOR_Y}`,
        ].join(" ");
    }

    return [
        `M${x1} ${TOKEN_ANCHOR_Y}`,
        `L${x1} ${y - radius}`,
        `Q${x1} ${y} ${x1 + radius} ${y}`,
        `L${x2 - radius} ${y}`,
        `Q${x2} ${y} ${x2} ${y - radius}`,
        `L${x2} ${TOKEN_ANCHOR_Y}`,
    ].join(" ");
}

// ---- Token card ----------------------------------------------------------------
function TokenCard({ token, refCb, isHighlighted, isDimmed, phraseHoverColor }: TokenCardProps) {
    const tokenColor = resolveColor(token.col);

    const tokenStyle: CssVars = {
        "--token-color":              tokenColor,
        "--token-color-soft":         withAlpha(tokenColor, 0.31),
        "--phrase-hover-color":       phraseHoverColor ?? tokenColor,
        "--phrase-hover-color-soft":  phraseHoverColor ? withAlpha(phraseHoverColor, 0.16) : "transparent",
        "--phrase-hover-color-ring":  phraseHoverColor ? withAlpha(phraseHoverColor, 0.36) : "transparent",
    };

    return (
        <div
            ref={refCb}
            className={[
                "token-card",
                isHighlighted ? "token-card--highlighted" : "",
                isDimmed      ? "token-card--dimmed"      : "",
            ].filter(Boolean).join(" ")}
            style={tokenStyle}
        >
            <span className="token-card__surface">{token.lemma ?? token.word}</span>
            <span className="token-card__word">{token.word}</span>
            <span className="token-card__translation">{token.tr}</span>
            <span className="token-card__pos">{token.pos}</span>
        </div>
    );
}

// ---- Compact phrase diagram ----------------------------------------------------
// collapsedPhraseIds stays local — it resets whenever `phrases` changes and
// nothing outside this component needs to observe it.
function PhraseDiagram({ tokenBoxes, phrases, hoveredPhraseId, onPhraseHover }: PhraseDiagramProps) {
    const [collapsedPhraseIds, setCollapsedPhraseIds] = useState<Set<string>>(() => new Set());

    useEffect(() => { setCollapsedPhraseIds(new Set()); }, [phrases]);

    const renderablePhrases = useMemo(() => getRenderablePhrases(phrases), [phrases]);

    const { childrenById, parentById } = useMemo(
        () => buildPhraseTree(renderablePhrases),
        [renderablePhrases]
    );

    const visiblePhrases = useMemo(
        () => getVisiblePhrases(renderablePhrases, collapsedPhraseIds, parentById),
        [renderablePhrases, collapsedPhraseIds, parentById]
    );

    const displayLevelsById = useMemo(
        () => buildVisibleDisplayLevels(visiblePhrases, childrenById),
        [visiblePhrases, childrenById]
    );

    const geometry = useMemo(() => {
        const sortedPhrases = [...visiblePhrases].sort((a, b) => {
            const aDisplayLevel = displayLevelsById.get(a.id) ?? 0;
            const bDisplayLevel = displayLevelsById.get(b.id) ?? 0;
            if (aDisplayLevel !== bDisplayLevel) return bDisplayLevel - aDisplayLevel;
            const aSpan = getPhraseSpan(a);
            const bSpan = getPhraseSpan(b);
            if (aSpan !== bSpan) return bSpan - aSpan;
            if (a.level !== b.level) return b.level - a.level;
            return a.id.localeCompare(b.id);
        });

        return sortedPhrases.map((phrase) => {
            const isCollapsible = (childrenById.get(phrase.id)?.length ?? 0) > 0;
            const isCollapsed   = collapsedPhraseIds.has(phrase.id);
            const labelText     = getPhraseDisplayLabel(phrase, isCollapsed, isCollapsible);
            const displayLevel  = displayLevelsById.get(phrase.id) ?? 0;
            return buildPhraseGeometry(phrase, tokenBoxes, displayLevel, labelText, isCollapsed, isCollapsible);
        });
    }, [visiblePhrases, childrenById, collapsedPhraseIds, tokenBoxes, displayLevelsById]);

    if (geometry.length === 0) return null;

    const maxDisplayLevel = Math.max(...geometry.map((item) => item.displayLevel));
    const svgW = Math.max(...tokenBoxes.map((box) => box.right)) + 32;
    const svgH = getPhraseY(maxDisplayLevel) + LABEL_TOP_GAP + LABEL_H + 18;

    const togglePhraseCollapse = (phraseId: string, isCollapsible: boolean): void => {
        if (!isCollapsible) return;
        setCollapsedPhraseIds((prev) => {
            const next = new Set(prev);
            if (next.has(phraseId)) next.delete(phraseId);
            else next.add(phraseId);
            return next;
        });
    };

    return (
        <svg className="sentence-analyzer__arcs" width={svgW} height={svgH}>
            {/* Layer 1: all arcs / dots / connector lines */}
            <g>
                {geometry.map((item) => {
                    const path = getCompactPhrasePath(item.x1, item.x2, item.y);
                    const labelY = item.y + LABEL_TOP_GAP;
                    const connectorY1 = item.y + LABEL_CONNECTOR_GAP;
                    const connectorY2 = labelY - 3;
                    const isHovered = hoveredPhraseId === item.phrase.id;

                    return (
                        <g key={`line-${item.phrase.id}`}>
                            <path
                                d={path}
                                stroke="#ffffff"
                                strokeWidth={ARC_HALO_W}
                                fill="none"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                            />
                            <path
                                d={path}
                                stroke={item.color}
                                strokeWidth={ARC_STROKE_W}
                                fill="none"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                opacity={item.isCollapsed ? 0.82 : 1}
                            />

                            {isHovered && (
                                <circle
                                    cx={item.midX}
                                    cy={item.y}
                                    r={DOT_HALO_R + 4}
                                    fill={withAlpha(item.color, 0.12)}
                                />
                            )}

                            <circle cx={item.midX} cy={item.y} r={DOT_HALO_R} fill="#ffffff" />
                            <circle cx={item.midX} cy={item.y} r={DOT_R} fill={item.color} />

                            <line
                                x1={item.midX}
                                y1={connectorY1}
                                x2={item.midX}
                                y2={connectorY2}
                                stroke="#ffffff"
                                strokeWidth={4}
                                strokeLinecap="round"
                            />
                            <line
                                x1={item.midX}
                                y1={connectorY1}
                                x2={item.midX}
                                y2={connectorY2}
                                stroke={item.color}
                                strokeWidth={1.75}
                                strokeLinecap="round"
                            />
                        </g>
                    );
                })}
            </g>

            {/* Layer 2: all labels always on top */}
            <g>
                {geometry.map((item) => {
                    const labelY = item.y + LABEL_TOP_GAP;
                    const isHovered = hoveredPhraseId === item.phrase.id;

                    return (
                        <g
                            key={`label-${item.phrase.id}`}
                            role={item.isCollapsible ? "button" : undefined}
                            tabIndex={item.isCollapsible ? 0 : -1}
                            aria-pressed={item.isCollapsible ? item.isCollapsed : undefined}
                            onMouseEnter={() => onPhraseHover(item.phrase.id)}
                            onMouseLeave={() => onPhraseHover(null)}
                            onFocus={() => onPhraseHover(item.phrase.id)}
                            onBlur={() => onPhraseHover(null)}
                            onClick={() => togglePhraseCollapse(item.phrase.id, item.isCollapsible)}
                            onKeyDown={(event) => {
                                if (!item.isCollapsible) return;
                                if (event.key === "Enter" || event.key === " ") {
                                    event.preventDefault();
                                    togglePhraseCollapse(item.phrase.id, item.isCollapsible);
                                }
                            }}
                            style={{ cursor: item.isCollapsible ? "pointer" : "default" }}
                        >
                            <rect
                                x={item.midX - item.labelWidth / 2}
                                y={labelY}
                                width={item.labelWidth}
                                height={LABEL_H}
                                rx={LABEL_H / 2}
                                fill={mixWithWhite(item.color, isHovered ? 0.82 : 0.9)}
                                stroke={
                                    item.isCollapsible || isHovered
                                        ? withAlpha(item.color, isHovered ? 0.62 : 0.34)
                                        : "none"
                                }
                                strokeWidth={item.isCollapsible || isHovered ? (isHovered ? 1.4 : 1) : 0}
                            />
                            <text
                                x={item.midX}
                                y={labelY + LABEL_H / 2 + 4.5}
                                textAnchor="middle"
                                fontSize="11"
                                fontWeight="700"
                                fill={item.color}
                                fontFamily="'DM Sans', sans-serif"
                                style={{ pointerEvents: "none", userSelect: "none" }}
                            >
                                {item.labelText}
                            </text>
                        </g>
                    );
                })}
            </g>
        </svg>
    );
}

// ---- Main component ------------------------------------------------------------
export default function SentenceAnalyzer() {
    // Shared language selection — same store as Challenge and Learn
    const { config, selectedLanguage, fetchConfig, setLanguage } = useConfigStore();

    // Last analysis result — persists across navigation
    const { data, setData } = useAnalysisStore();

    // Ephemeral local state
    const [inputText,       setInputText]       = useState("");
    const [loading,         setLoading]         = useState(false);
    const [error,           setError]           = useState<string | null>(null);
    const [tokenBoxes,      setTokenBoxes]      = useState<TokenBox[] | null>(null);
    const [hoveredPhraseId, setHoveredPhraseId] = useState<string | null>(null);

    const containerRef = useRef<HTMLDivElement | null>(null);
    const tokenRefs    = useRef<Array<HTMLDivElement | null>>([]);

    // Fetch config once (no-op if already loaded by Challenge or Learn)
    useEffect(() => { fetchConfig(); }, [fetchConfig]);

    const hoveredPhrase = useMemo(
        () => data?.phrases.find((phrase) => phrase.id === hoveredPhraseId) ?? null,
        [data, hoveredPhraseId]
    );

    const hoveredTokenIds    = useMemo(() => new Set<number>(hoveredPhrase?.tids ?? []), [hoveredPhrase]);
    const hoveredPhraseColor = hoveredPhrase ? resolveColor(hoveredPhrase.label) : null;

    // Recalculate token bounding boxes whenever new data arrives
    useLayoutEffect(() => {
        if (!data) return;
        tokenRefs.current = tokenRefs.current.slice(0, data.tokens.length);

        const frame = requestAnimationFrame(() => {
            if (!containerRef.current) return;

            const baseRect   = containerRef.current.getBoundingClientRect();
            const nextBoxes  = tokenRefs.current.map((element) => {
                if (!element) return { left: 0, right: 0, center: 0, width: 0 };
                const rect   = element.getBoundingClientRect();
                const left   = rect.left - baseRect.left;
                const width  = rect.width;
                return { left, right: left + width, center: left + width / 2, width };
            });

            setTokenBoxes(nextBoxes);
        });

        return () => cancelAnimationFrame(frame);
    }, [data]);

    const handleAnalyze = async (): Promise<void> => {
        const text = inputText.trim();
        if (!text || loading) return;

        tokenRefs.current = [];
        setTokenBoxes(null);
        setHoveredPhraseId(null);
        setError(null);
        setData(null as any); // clear stale result while loading
        setLoading(true);

        try {
            const result = await analyzeSentence(selectedLanguage, text);
            setData(result);
        } catch (e: unknown) {
            setError(e instanceof Error ? e.message : "Analysis failed. Please try again.");
        } finally {
            setLoading(false);
        }
    };

    const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>): void => {
        if (e.key === "Enter") handleAnalyze();
    };

    const languages = config?.languages ?? [];

    return (
        <div className="sentence-analyzer">
            <div className="sentence-analyzer__container">
                <div className="sentence-analyzer__header">
                    <p className="sentence-analyzer__eyebrow">Linguistic Breakdown</p>
                    <h1 className="sentence-analyzer__title">Sentence Analyzer</h1>
                </div>

                {/* Input row */}
                <div className="sentence-analyzer__sentence-pill">
                    <svg
                        className="sentence-analyzer__sentence-icon"
                        width="18"
                        height="18"
                        viewBox="0 0 24 24"
                        fill="none"
                        strokeWidth="2"
                        strokeLinecap="round"
                        onClick={handleAnalyze}
                        style={{ cursor: "pointer", flexShrink: 0 }}
                    >
                        <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                        <path d="M19.07 4.93a10 10 0 0 1 0 14.14" />
                        <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
                    </svg>

                    <input
                        className="sentence-analyzer__sentence-text"
                        value={inputText}
                        onChange={(e) => setInputText(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder="Type a sentence and press Enter…"
                        spellCheck={false}
                        disabled={loading}
                    />
                </div>

                {/* Controls row: language selector + analyze button */}
                <div className="sentence-analyzer__switcher" style={{ marginBottom: 24 }}>
                    {languages.length > 0 && (
                        <select
                            value={selectedLanguage}
                            onChange={(e) => setLanguage(e.target.value)}
                            disabled={loading}
                            className="sentence-analyzer__switch-button"
                            style={{ cursor: "pointer" }}
                        >
                            {languages.map((lang) => (
                                <option key={lang} value={lang}>
                                    {lang.charAt(0).toUpperCase() + lang.slice(1)}
                                </option>
                            ))}
                        </select>
                    )}

                    <button
                        type="button"
                        onClick={handleAnalyze}
                        disabled={loading || !inputText.trim()}
                        className="sentence-analyzer__switch-button sentence-analyzer__switch-button--active"
                        style={{
                            opacity: loading || !inputText.trim() ? 0.5 : 1,
                            cursor:  loading || !inputText.trim() ? "not-allowed" : "pointer",
                        }}
                    >
                        {loading ? "Analyzing…" : "Analyze"}
                    </button>
                </div>

                {data    && <p className="sentence-analyzer__romanization">{data.romanization}</p>}
                {error   && <p style={{ color: "#C1666B", fontSize: 13, marginBottom: 16, textAlign: "center" }}>{error}</p>}
                {!data && !loading && !error && (
                    <p className="sentence-analyzer__romanization">
                        Enter a sentence above to see a full linguistic breakdown.
                    </p>
                )}

                {data && (
                    <div className="sentence-analyzer__panel">
                        <div ref={containerRef} className="sentence-analyzer__canvas">
                            <div className="sentence-analyzer__tokens">
                                {data.tokens.map((token, i) => (
                                    <TokenCard
                                        key={`${token.id}`}
                                        token={token}
                                        refCb={(el) => { tokenRefs.current[i] = el; }}
                                        isHighlighted={hoveredTokenIds.has(token.id)}
                                        isDimmed={hoveredPhraseId !== null && !hoveredTokenIds.has(token.id)}
                                        phraseHoverColor={hoveredPhraseColor}
                                    />
                                ))}
                            </div>

                            {tokenBoxes && tokenBoxes.length === data.tokens.length && (
                                <PhraseDiagram
                                    tokenBoxes={tokenBoxes}
                                    phrases={data.phrases}
                                    hoveredPhraseId={hoveredPhraseId}
                                    onPhraseHover={setHoveredPhraseId}
                                />
                            )}
                        </div>
                    </div>
                )}

                <div className="sentence-analyzer__legend">
                    {LEGEND_ITEMS.map((item) => {
                        const color = resolveColor(item.key);
                        return (
                            <div key={item.label} className="sentence-analyzer__legend-item">
                                <div className="sentence-analyzer__legend-dot" style={{ background: color }} />
                                <span className="sentence-analyzer__legend-label">{item.label}</span>
                            </div>
                        );
                    })}
                </div>
            </div>
        </div>
    );
}