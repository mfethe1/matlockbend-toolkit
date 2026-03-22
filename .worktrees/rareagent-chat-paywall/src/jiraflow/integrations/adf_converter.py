"""
Jira Atlassian Document Format (ADF) to Markdown converter.

Converts rich text from Jira issues/comments to Markdown for:
- LLM context (cleaner, fewer tokens)
- Display in non-Jira UIs
- Export/reporting
"""

from typing import Any

import structlog

logger = structlog.get_logger()


class ADFToMarkdown:
    """
    Convert Atlassian Document Format (ADF) to Markdown.

    Handles all standard ADF node types:
    - Paragraphs, headings, blockquotes
    - Lists (ordered, bullet, task)
    - Code blocks and inline code
    - Tables
    - Panels (info, warning, error, success, note)
    - Media (images, files)
    - Mentions, links, emojis
    - Text formatting (bold, italic, underline, strike, etc.)
    """

    def __init__(self, include_mentions: bool = True):
        """
        Initialize converter.

        Args:
            include_mentions: If True, convert @mentions to readable text.
                            If False, strip mentions entirely.
        """
        self.include_mentions = include_mentions

    def convert(self, adf: dict[str, Any] | None) -> str:
        """
        Convert ADF document to Markdown.

        Args:
            adf: ADF document dict (from Jira API)

        Returns:
            Markdown string
        """
        if not adf:
            return ""

        if not isinstance(adf, dict):
            return str(adf)

        # Check if it's a valid ADF document
        if adf.get("type") != "doc":
            # Might be a plain text fallback
            if "content" not in adf:
                return str(adf)

        content = adf.get("content", [])
        return self._process_nodes(content).strip()

    def _process_nodes(self, nodes: list[dict]) -> str:
        """Process a list of ADF nodes."""
        result = []
        for node in nodes:
            processed = self._process_node(node)
            if processed:
                result.append(processed)
        return "\n\n".join(result)

    def _process_node(self, node: dict) -> str:
        """Process a single ADF node."""
        node_type = node.get("type", "")

        handlers = {
            "paragraph": self._handle_paragraph,
            "heading": self._handle_heading,
            "bulletList": self._handle_bullet_list,
            "orderedList": self._handle_ordered_list,
            "listItem": self._handle_list_item,
            "taskList": self._handle_task_list,
            "taskItem": self._handle_task_item,
            "codeBlock": self._handle_code_block,
            "blockquote": self._handle_blockquote,
            "rule": self._handle_rule,
            "table": self._handle_table,
            "tableRow": self._handle_table_row,
            "tableHeader": self._handle_table_cell,
            "tableCell": self._handle_table_cell,
            "panel": self._handle_panel,
            "expand": self._handle_expand,
            "mediaGroup": self._handle_media_group,
            "mediaSingle": self._handle_media_single,
            "media": self._handle_media,
            "text": self._handle_text,
            "hardBreak": lambda n: "\n",
            "mention": self._handle_mention,
            "emoji": self._handle_emoji,
            "inlineCard": self._handle_inline_card,
            "status": self._handle_status,
            "date": self._handle_date,
        }

        handler = handlers.get(node_type)
        if handler:
            return handler(node)

        # Unknown node type - try to extract content
        if "content" in node:
            return self._process_inline_content(node.get("content", []))

        logger.debug("unknown_adf_node_type", node_type=node_type)
        return ""

    def _handle_paragraph(self, node: dict) -> str:
        """Convert paragraph node."""
        content = node.get("content", [])
        return self._process_inline_content(content)

    def _handle_heading(self, node: dict) -> str:
        """Convert heading node."""
        level = node.get("attrs", {}).get("level", 1)
        content = self._process_inline_content(node.get("content", []))
        prefix = "#" * min(level, 6)
        return f"{prefix} {content}"

    def _handle_bullet_list(self, node: dict) -> str:
        """Convert bullet list."""
        items = []
        for item in node.get("content", []):
            item_content = self._handle_list_item(item)
            items.append(f"- {item_content}")
        return "\n".join(items)

    def _handle_ordered_list(self, node: dict) -> str:
        """Convert ordered list."""
        items = []
        start = node.get("attrs", {}).get("order", 1)
        for i, item in enumerate(node.get("content", []), start=start):
            item_content = self._handle_list_item(item)
            items.append(f"{i}. {item_content}")
        return "\n".join(items)

    def _handle_list_item(self, node: dict) -> str:
        """Convert list item."""
        content = node.get("content", [])
        parts = []
        for child in content:
            if child.get("type") == "paragraph":
                parts.append(self._process_inline_content(child.get("content", [])))
            elif child.get("type") in ("bulletList", "orderedList"):
                # Nested list - indent
                nested = self._process_node(child)
                nested_lines = nested.split("\n")
                indented = "\n".join("  " + line for line in nested_lines)
                parts.append("\n" + indented)
            else:
                parts.append(self._process_node(child))
        return "".join(parts)

    def _handle_task_list(self, node: dict) -> str:
        """Convert task list (checkboxes)."""
        items = []
        for item in node.get("content", []):
            items.append(self._handle_task_item(item))
        return "\n".join(items)

    def _handle_task_item(self, node: dict) -> str:
        """Convert task item."""
        attrs = node.get("attrs", {})
        checked = attrs.get("state") == "DONE"
        checkbox = "[x]" if checked else "[ ]"
        content = self._process_inline_content(node.get("content", []))
        return f"- {checkbox} {content}"

    def _handle_code_block(self, node: dict) -> str:
        """Convert code block."""
        attrs = node.get("attrs", {})
        language = attrs.get("language", "")

        # Code blocks contain text nodes
        content = node.get("content", [])
        code_text = "".join(c.get("text", "") for c in content if c.get("type") == "text")

        return f"```{language}\n{code_text}\n```"

    def _handle_blockquote(self, node: dict) -> str:
        """Convert blockquote."""
        content = self._process_nodes(node.get("content", []))
        lines = content.split("\n")
        return "\n".join(f"> {line}" for line in lines)

    def _handle_rule(self, node: dict) -> str:
        """Convert horizontal rule."""
        return "---"

    def _handle_table(self, node: dict) -> str:
        """Convert table to Markdown."""
        rows = node.get("content", [])
        if not rows:
            return ""

        result = []
        for i, row in enumerate(rows):
            cells = self._handle_table_row(row)
            result.append(f"| {cells} |")

            # Add header separator after first row
            if i == 0:
                col_count = len(row.get("content", []))
                separator = "| " + " | ".join(["---"] * col_count) + " |"
                result.append(separator)

        return "\n".join(result)

    def _handle_table_row(self, node: dict) -> str:
        """Convert table row."""
        cells = []
        for cell in node.get("content", []):
            cell_content = self._handle_table_cell(cell)
            cells.append(cell_content)
        return " | ".join(cells)

    def _handle_table_cell(self, node: dict) -> str:
        """Convert table cell."""
        content = node.get("content", [])
        # Flatten paragraphs in cells
        parts = []
        for child in content:
            if child.get("type") == "paragraph":
                parts.append(self._process_inline_content(child.get("content", [])))
            else:
                parts.append(self._process_node(child))
        return " ".join(parts).replace("|", "\\|")  # Escape pipes

    def _handle_panel(self, node: dict) -> str:
        """Convert panel (info/warning/error boxes)."""
        attrs = node.get("attrs", {})
        panel_type = attrs.get("panelType", "info")

        # Map panel types to emoji indicators
        indicators = {
            "info": "ℹ️",
            "note": "📝",
            "warning": "⚠️",
            "error": "❌",
            "success": "✅",
        }
        indicator = indicators.get(panel_type, "📌")

        content = self._process_nodes(node.get("content", []))
        lines = content.split("\n")

        # Format as blockquote with indicator
        result = [f"> {indicator} **{panel_type.upper()}**"]
        result.extend(f"> {line}" for line in lines)
        return "\n".join(result)

    def _handle_expand(self, node: dict) -> str:
        """Convert expand/collapse section."""
        attrs = node.get("attrs", {})
        title = attrs.get("title", "Details")
        content = self._process_nodes(node.get("content", []))

        # Use HTML details tag (works in GitHub Markdown)
        return f"<details>\n<summary>{title}</summary>\n\n{content}\n\n</details>"

    def _handle_media_group(self, node: dict) -> str:
        """Convert media group."""
        items = []
        for child in node.get("content", []):
            items.append(self._handle_media(child))
        return "\n".join(items)

    def _handle_media_single(self, node: dict) -> str:
        """Convert single media item."""
        content = node.get("content", [])
        if content:
            return self._handle_media(content[0])
        return ""

    def _handle_media(self, node: dict) -> str:
        """Convert media (image/file)."""
        attrs = node.get("attrs", {})
        media_type = attrs.get("type", "file")
        alt = attrs.get("alt", "media")

        # Jira uses internal IDs, not direct URLs
        # We can only provide a placeholder
        media_id = attrs.get("id", "unknown")

        if media_type == "image":
            return f"![{alt}](attachment:{media_id})"
        else:
            filename = attrs.get("filename", f"file-{media_id}")
            return f"📎 [{filename}](attachment:{media_id})"

    def _handle_text(self, node: dict) -> str:
        """Convert text node with marks (formatting)."""
        text = node.get("text", "")
        marks = node.get("marks", [])

        for mark in marks:
            mark_type = mark.get("type", "")
            attrs = mark.get("attrs", {})

            if mark_type == "strong":
                text = f"**{text}**"
            elif mark_type == "em":
                text = f"*{text}*"
            elif mark_type == "strike":
                text = f"~~{text}~~"
            elif mark_type == "underline":
                # Markdown doesn't have underline, use HTML
                text = f"<u>{text}</u>"
            elif mark_type == "code":
                text = f"`{text}`"
            elif mark_type == "link":
                href = attrs.get("href", "")
                text = f"[{text}]({href})"
            elif mark_type == "textColor":
                # Skip color, not supported in basic Markdown
                pass
            elif mark_type == "subsup":
                # Subscript/superscript
                sub_type = attrs.get("type", "")
                if sub_type == "sub":
                    text = f"<sub>{text}</sub>"
                elif sub_type == "sup":
                    text = f"<sup>{text}</sup>"

        return text

    def _handle_mention(self, node: dict) -> str:
        """Convert @mention."""
        if not self.include_mentions:
            return ""

        attrs = node.get("attrs", {})
        # Try to get display text
        text = attrs.get("text", attrs.get("id", "user"))
        return f"@{text}"

    def _handle_emoji(self, node: dict) -> str:
        """Convert emoji."""
        attrs = node.get("attrs", {})

        # Jira uses shortcodes, try to map to Unicode
        shortcode = attrs.get("shortName", "")
        text = attrs.get("text", "")

        # If we have the actual emoji text, use it
        if text:
            return text

        # Common Jira emoji mappings
        emoji_map = {
            ":thumbsup:": "👍",
            ":thumbsdown:": "👎",
            ":smile:": "😊",
            ":sad:": "😢",
            ":check:": "✅",
            ":cross:": "❌",
            ":warning:": "⚠️",
            ":star:": "⭐",
            ":fire:": "🔥",
            ":bug:": "🐛",
            ":rocket:": "🚀",
            ":clock:": "🕐",
            ":calendar:": "📅",
            ":email:": "📧",
            ":phone:": "📱",
        }

        return emoji_map.get(shortcode, shortcode)

    def _handle_inline_card(self, node: dict) -> str:
        """Convert inline card (smart link)."""
        attrs = node.get("attrs", {})
        url = attrs.get("url", "")

        # Try to extract a title from the URL
        if url:
            # Simple title extraction
            if "atlassian.net" in url and "/browse/" in url:
                # Jira issue link
                issue_key = url.split("/browse/")[-1].split("?")[0]
                return f"[{issue_key}]({url})"
            return f"[Link]({url})"

        return ""

    def _handle_status(self, node: dict) -> str:
        """Convert status lozenge."""
        attrs = node.get("attrs", {})
        text = attrs.get("text", "Status")
        color = attrs.get("color", "neutral")

        # Map colors to emoji
        color_emoji = {
            "neutral": "⚪",
            "blue": "🔵",
            "green": "🟢",
            "yellow": "🟡",
            "red": "🔴",
            "purple": "🟣",
        }

        emoji = color_emoji.get(color, "⚪")
        return f"{emoji} {text}"

    def _handle_date(self, node: dict) -> str:
        """Convert date node."""
        attrs = node.get("attrs", {})
        timestamp = attrs.get("timestamp", "")

        if timestamp:
            # Timestamp is milliseconds
            try:
                from datetime import datetime

                dt = datetime.fromtimestamp(int(timestamp) / 1000)
                return dt.strftime("%Y-%m-%d")
            except (ValueError, TypeError):
                pass

        return str(timestamp)

    def _process_inline_content(self, nodes: list[dict]) -> str:
        """Process inline content nodes (text, mentions, etc.)."""
        parts = []
        for node in nodes:
            node_type = node.get("type", "")
            if node_type == "text":
                parts.append(self._handle_text(node))
            elif node_type == "mention":
                parts.append(self._handle_mention(node))
            elif node_type == "emoji":
                parts.append(self._handle_emoji(node))
            elif node_type == "inlineCard":
                parts.append(self._handle_inline_card(node))
            elif node_type == "status":
                parts.append(self._handle_status(node))
            elif node_type == "date":
                parts.append(self._handle_date(node))
            elif node_type == "hardBreak":
                parts.append("\n")
            else:
                # Unknown inline type
                logger.debug("unknown_inline_type", node_type=node_type)
        return "".join(parts)


# Convenience function
def adf_to_markdown(adf: dict[str, Any] | None, include_mentions: bool = True) -> str:
    """
    Convert ADF document to Markdown.

    Args:
        adf: ADF document from Jira API
        include_mentions: Whether to include @mentions

    Returns:
        Markdown string
    """
    converter = ADFToMarkdown(include_mentions=include_mentions)
    return converter.convert(adf)


# Reverse converter for creating Jira content
class MarkdownToADF:
    """
    Convert Markdown to Atlassian Document Format (ADF).

    Used when creating/updating Jira issues from Markdown content.
    Handles basic Markdown syntax.
    """

    def convert(self, markdown: str) -> dict[str, Any]:
        """
        Convert Markdown to ADF document.

        Args:
            markdown: Markdown text

        Returns:
            ADF document dict
        """
        if not markdown:
            return self._empty_doc()

        lines = markdown.split("\n")
        content = []
        i = 0

        while i < len(lines):
            line = lines[i]

            # Skip empty lines
            if not line.strip():
                i += 1
                continue

            # Heading
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                text = line.lstrip("# ").strip()
                content.append(self._heading(level, text))
                i += 1
                continue

            # Code block
            if line.startswith("```"):
                lang = line[3:].strip()
                code_lines = []
                i += 1
                while i < len(lines) and not lines[i].startswith("```"):
                    code_lines.append(lines[i])
                    i += 1
                content.append(self._code_block("\n".join(code_lines), lang))
                i += 1
                continue

            # Bullet list
            if line.startswith("- ") or line.startswith("* "):
                items = []
                while i < len(lines) and (lines[i].startswith("- ") or lines[i].startswith("* ")):
                    items.append(lines[i][2:].strip())
                    i += 1
                content.append(self._bullet_list(items))
                continue

            # Ordered list
            if len(line) > 2 and line[0].isdigit() and line[1] in (".", ")"):
                items = []
                while i < len(lines) and len(lines[i]) > 2 and lines[i][0].isdigit():
                    # Strip the number prefix
                    item_text = lines[i].split(". ", 1)[-1].split(") ", 1)[-1]
                    items.append(item_text.strip())
                    i += 1
                content.append(self._ordered_list(items))
                continue

            # Blockquote
            if line.startswith("> "):
                quote_lines = []
                while i < len(lines) and lines[i].startswith("> "):
                    quote_lines.append(lines[i][2:])
                    i += 1
                content.append(self._blockquote("\n".join(quote_lines)))
                continue

            # Horizontal rule
            if line.strip() in ("---", "***", "___"):
                content.append({"type": "rule"})
                i += 1
                continue

            # Regular paragraph
            content.append(self._paragraph(line))
            i += 1

        return {
            "type": "doc",
            "version": 1,
            "content": content,
        }

    def _empty_doc(self) -> dict[str, Any]:
        """Create empty ADF document."""
        return {
            "type": "doc",
            "version": 1,
            "content": [],
        }

    def _paragraph(self, text: str) -> dict[str, Any]:
        """Create paragraph node."""
        return {
            "type": "paragraph",
            "content": self._parse_inline(text),
        }

    def _heading(self, level: int, text: str) -> dict[str, Any]:
        """Create heading node."""
        return {
            "type": "heading",
            "attrs": {"level": min(level, 6)},
            "content": self._parse_inline(text),
        }

    def _code_block(self, code: str, language: str = "") -> dict[str, Any]:
        """Create code block node."""
        return {
            "type": "codeBlock",
            "attrs": {"language": language} if language else {},
            "content": [{"type": "text", "text": code}],
        }

    def _bullet_list(self, items: list[str]) -> dict[str, Any]:
        """Create bullet list node."""
        return {
            "type": "bulletList",
            "content": [
                {
                    "type": "listItem",
                    "content": [self._paragraph(item)],
                }
                for item in items
            ],
        }

    def _ordered_list(self, items: list[str]) -> dict[str, Any]:
        """Create ordered list node."""
        return {
            "type": "orderedList",
            "content": [
                {
                    "type": "listItem",
                    "content": [self._paragraph(item)],
                }
                for item in items
            ],
        }

    def _blockquote(self, text: str) -> dict[str, Any]:
        """Create blockquote node."""
        return {
            "type": "blockquote",
            "content": [self._paragraph(line) for line in text.split("\n") if line],
        }

    def _parse_inline(self, text: str) -> list[dict[str, Any]]:
        """Parse inline formatting in text."""
        # Simple implementation - just handle basic patterns
        content = []
        remaining = text

        while remaining:
            # Bold: **text**
            if "**" in remaining:
                idx = remaining.index("**")
                if idx > 0:
                    content.append({"type": "text", "text": remaining[:idx]})
                remaining = remaining[idx + 2 :]
                end_idx = remaining.find("**")
                if end_idx != -1:
                    bold_text = remaining[:end_idx]
                    content.append(
                        {
                            "type": "text",
                            "text": bold_text,
                            "marks": [{"type": "strong"}],
                        }
                    )
                    remaining = remaining[end_idx + 2 :]
                    continue

            # Italic: *text*
            if "*" in remaining:
                idx = remaining.index("*")
                if idx > 0:
                    content.append({"type": "text", "text": remaining[:idx]})
                remaining = remaining[idx + 1 :]
                end_idx = remaining.find("*")
                if end_idx != -1:
                    italic_text = remaining[:end_idx]
                    content.append(
                        {
                            "type": "text",
                            "text": italic_text,
                            "marks": [{"type": "em"}],
                        }
                    )
                    remaining = remaining[end_idx + 1 :]
                    continue

            # Inline code: `text`
            if "`" in remaining:
                idx = remaining.index("`")
                if idx > 0:
                    content.append({"type": "text", "text": remaining[:idx]})
                remaining = remaining[idx + 1 :]
                end_idx = remaining.find("`")
                if end_idx != -1:
                    code_text = remaining[:end_idx]
                    content.append(
                        {
                            "type": "text",
                            "text": code_text,
                            "marks": [{"type": "code"}],
                        }
                    )
                    remaining = remaining[end_idx + 1 :]
                    continue

            # Link: [text](url)
            if "[" in remaining and "](" in remaining:
                idx = remaining.index("[")
                if idx > 0:
                    content.append({"type": "text", "text": remaining[:idx]})
                remaining = remaining[idx + 1 :]
                end_text = remaining.find("](")
                if end_text != -1:
                    link_text = remaining[:end_text]
                    remaining = remaining[end_text + 2 :]
                    end_url = remaining.find(")")
                    if end_url != -1:
                        link_url = remaining[:end_url]
                        content.append(
                            {
                                "type": "text",
                                "text": link_text,
                                "marks": [{"type": "link", "attrs": {"href": link_url}}],
                            }
                        )
                        remaining = remaining[end_url + 1 :]
                        continue

            # No more formatting - add remaining text
            if remaining:
                content.append({"type": "text", "text": remaining})
            break

        return content if content else [{"type": "text", "text": text}]


def markdown_to_adf(markdown: str) -> dict[str, Any]:
    """
    Convert Markdown to ADF document.

    Args:
        markdown: Markdown text

    Returns:
        ADF document dict for Jira API
    """
    converter = MarkdownToADF()
    return converter.convert(markdown)
