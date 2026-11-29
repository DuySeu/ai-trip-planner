import { describe, expect, it } from "vitest";
import type { CitedSource, Message } from "../api/api.types.ts";
import { copyText, sourceLabel, sourcesOf, splitCitations } from "./citations.ts";

const VN: CitedSource = { n: 1, title: "VnExpress", url: "https://vnexpress.net/a" };
const DL: CitedSource = { n: 2, title: null, url: "https://www.dulich.vn/b" };
const S = [VN, DL];

const message = (metadata: Message["metadata"]): Message => ({
  id: "m",
  role: "assistant",
  content: "x",
  intent: "advice",
  metadata,
  created_at: "",
});

describe("splitCitations", () => {
  it("turns_a_known_number_into_a_cite_part", () => {
    expect(splitCitations("Lễ hội pháo hoa [1].", S)).toEqual([
      { kind: "text", text: "Lễ hội pháo hoa " },
      { kind: "cite", source: VN },
      { kind: "text", text: "." },
    ]);
  });

  it("reads_adjacent_and_comma_groups", () => {
    const cites = (text: string) => splitCitations(text, S).filter((p) => p.kind === "cite");
    expect(cites("a [1][2]")).toHaveLength(2);
    expect(cites("a [1, 2]")).toHaveLength(2);
  });

  it("keeps_unknown_numbers_and_words_as_text", () => {
    const text = "Năm [2026] và [7] [note] [1, 9]";
    expect(splitCitations(text, S)).toEqual([{ kind: "text", text }]);
  });

  it("keeps_brackets_as_text_without_sources", () => {
    expect(splitCitations("[1]", [])).toEqual([{ kind: "text", text: "[1]" }]);
  });
});

describe("sources helpers", () => {
  it("label_falls_back_to_the_hostname", () => {
    expect(sourceLabel(VN)).toBe("VnExpress");
    expect(sourceLabel(DL)).toBe("www.dulich.vn");
  });

  it("copy_text_appends_the_sources", () => {
    expect(copyText("Đáp án [1]", S.slice(0, 1), "Sources:")).toBe("Đáp án [1]\n\nSources:\n[1] VnExpress – https://vnexpress.net/a");
    expect(copyText("x", [], "Sources:")).toBe("x");
  });

  it("sources_of_reads_only_advice_sources", () => {
    expect(sourcesOf(message({ searched: true, sources: S }))).toEqual(S);
    expect(sourcesOf(message({ searched: true }))).toEqual([]);
    expect(sourcesOf(message(null))).toEqual([]);
    expect(sourcesOf(message({ kind: "suggestions", cards: [] }))).toEqual([]);
  });
});
