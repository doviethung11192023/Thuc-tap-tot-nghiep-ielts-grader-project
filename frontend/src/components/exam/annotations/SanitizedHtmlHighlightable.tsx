"use client";

import React, { useMemo } from "react";
import { sanitizeHtml } from "@/lib/sanitize-html";
import { parseSanitizedHtmlToNodes, type HtmlAstNode } from "@/lib/highlight-segments";
import { HighlightableText } from "./HighlightableText";

interface SanitizedHtmlHighlightableProps {
  scopePrefix: string;
  scopeLabel?: string;
  html: string;
  className?: string;
}

const VOID_TAGS = new Set(["br", "col"]);

function renderAstNodes(
  nodes: HtmlAstNode[],
  scopePrefix: string,
  scopeLabel?: string
): React.ReactNode[] {
  return nodes.map((node, idx) => {
    if (node.kind === "text") {
      return (
        <HighlightableText
          key={`t-${node.textIndex}-${idx}`}
          scopeId={`${scopePrefix}:t${node.textIndex}`}
          scopeLabel={scopeLabel}
          text={node.text}
        />
      );
    }
    const Tag = node.tag as keyof React.JSX.IntrinsicElements;
    if (VOID_TAGS.has(node.tag)) {
      return <Tag key={`el-${idx}`} {...(node.props as Record<string, unknown>)} />;
    }
    return (
      <Tag key={`el-${idx}`} {...(node.props as Record<string, unknown>)}>
        {renderAstNodes(node.children, scopePrefix, scopeLabel)}
      </Tag>
    );
  });
}

export const SanitizedHtmlHighlightable = React.memo(function SanitizedHtmlHighlightable({
  scopePrefix,
  scopeLabel,
  html,
  className,
}: SanitizedHtmlHighlightableProps) {
  const ast = useMemo(() => {
    const clean = sanitizeHtml(html);
    return parseSanitizedHtmlToNodes(clean);
  }, [html]);

  return <span className={className}>{renderAstNodes(ast, scopePrefix, scopeLabel)}</span>;
});
