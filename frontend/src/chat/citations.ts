import type { CitedSource, Message } from "../api/api.types.ts";

export type CitedPart = { kind: "text"; text: string } | { kind: "cite"; source: CitedSource };

// [1], [1, 2]; adjacent groups like [1][2] are two matches
const CITATION = /\[(\d+(?:\s*,\s*\d+)*)\]/g;

// Split an answer into text and citations; a group with any number that is not a source stays text
export function splitCitations(text: string, sources: readonly CitedSource[]): CitedPart[] {
  const parts: CitedPart[] = [];
  let plain = "";
  let last = 0;
  for (const match of text.matchAll(CITATION)) {
    const cited = (match[1] ?? "").split(",").map((n) => sources.find((s) => s.n === Number(n.trim())));
    if (cited.some((s) => s === undefined)) continue;
    plain += text.slice(last, match.index);
    if (plain) parts.push({ kind: "text", text: plain });
    plain = "";
    for (const source of cited) parts.push({ kind: "cite", source: source as CitedSource });
    last = match.index + match[0].length;
  }
  plain += text.slice(last);
  if (plain) parts.push({ kind: "text", text: plain });
  return parts;
}

// The sources of a web answer, none for any other message
export function sourcesOf(message: Message): CitedSource[] {
  const meta = message.metadata;
  return meta !== null && "sources" in meta && Array.isArray(meta.sources) ? meta.sources : [];
}

// A source's title, else its hostname
export function sourceLabel(source: CitedSource): string {
  return source.title?.trim() || hostname(source.url);
}

// The url's hostname, or the url itself when it does not parse
export function hostname(url: string): string {
  try {
    return new URL(url).hostname;
  } catch {
    return url;
  }
}

// The answer as copied: its text, then one "[n] label – url" line per source
export function copyText(content: string, sources: readonly CitedSource[], heading: string): string {
  if (sources.length === 0) return content;
  const lines = sources.map((s) => `[${s.n}] ${sourceLabel(s)} – ${s.url}`);
  return `${content}\n\n${heading}\n${lines.join("\n")}`;
}
