"use client";

import React from "react";

interface MessageContentProps {
  content: string;
}

function renderInline(text: string, keyPrefix: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let index = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      nodes.push(
        <strong key={`${keyPrefix}-b-${index}`} className="font-semibold text-white">
          {token.slice(2, -2)}
        </strong>
      );
    } else {
      nodes.push(
        <code
          key={`${keyPrefix}-c-${index}`}
          className="rounded bg-slate-800 px-1 py-0.5 font-mono text-[0.85em] text-sky-300"
        >
          {token.slice(1, -1)}
        </code>
      );
    }
    lastIndex = match.index + token.length;
    index += 1;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }
  return nodes;
}

/**
 * Minimal, dependency-free markdown renderer for assistant answers.
 * Supports headings, bullet/numbered lists, fenced code blocks, bold and
 * inline code. It never injects raw HTML.
 */
export const MessageContent: React.FC<MessageContentProps> = ({ content }) => {
  const blocks = content.split(/```/);

  return (
    <div className="space-y-2.5 text-[13.5px] leading-relaxed text-slate-200">
      {blocks.map((block, blockIndex) => {
        const isCode = blockIndex % 2 === 1;
        if (isCode) {
          const [maybeLang, ...rest] = block.split("\n");
          const hasLang = /^[a-zA-Z0-9_+-]{1,20}$/.test(maybeLang.trim());
          const code = (hasLang ? rest.join("\n") : block).replace(/\s+$/, "");
          return (
            <pre
              key={`code-${blockIndex}`}
              className="overflow-x-auto rounded-lg border border-slate-800 bg-[#0a0f1a] p-3 font-mono text-xs text-slate-200"
            >
              <code>{code}</code>
            </pre>
          );
        }

        const lines = block.split("\n");
        const rendered: React.ReactNode[] = [];
        let listBuffer: string[] = [];
        let listType: "ul" | "ol" | null = null;

        const flushList = (key: string) => {
          if (listBuffer.length === 0 || !listType) return;
          const items = listBuffer.map((item, itemIndex) => (
            <li key={`${key}-li-${itemIndex}`} className="ml-4 list-outside">
              {renderInline(item, `${key}-${itemIndex}`)}
            </li>
          ));
          rendered.push(
            listType === "ul" ? (
              <ul key={`${key}-ul`} className="list-disc space-y-1">
                {items}
              </ul>
            ) : (
              <ol key={`${key}-ol`} className="list-decimal space-y-1">
                {items}
              </ol>
            )
          );
          listBuffer = [];
          listType = null;
        };

        lines.forEach((line, lineIndex) => {
          const trimmed = line.trim();
          if (!trimmed) {
            flushList(`list-${blockIndex}-${lineIndex}`);
            return;
          }

          const bullet = trimmed.match(/^[-*]\s+(.*)$/);
          const numbered = trimmed.match(/^\d+[.)]\s+(.*)$/);
          if (bullet) {
            if (listType === "ol") flushList(`list-${blockIndex}-${lineIndex}`);
            listType = "ul";
            listBuffer.push(bullet[1]);
            return;
          }
          if (numbered) {
            if (listType === "ul") flushList(`list-${blockIndex}-${lineIndex}`);
            listType = "ol";
            listBuffer.push(numbered[1]);
            return;
          }

          flushList(`list-${blockIndex}-${lineIndex}`);

          const heading = trimmed.match(/^(#{1,4})\s+(.*)$/);
          if (heading) {
            const level = heading[1].length;
            const size = level <= 2 ? "text-sm font-semibold" : "text-[13px] font-semibold";
            rendered.push(
              <p key={`h-${blockIndex}-${lineIndex}`} className={`${size} text-white`}>
                {renderInline(heading[2], `h-${blockIndex}-${lineIndex}`)}
              </p>
            );
            return;
          }

          rendered.push(
            <p key={`p-${blockIndex}-${lineIndex}`}>
              {renderInline(trimmed, `p-${blockIndex}-${lineIndex}`)}
            </p>
          );
        });

        flushList(`list-${blockIndex}-final`);

        return <React.Fragment key={`block-${blockIndex}`}>{rendered}</React.Fragment>;
      })}
    </div>
  );
};
