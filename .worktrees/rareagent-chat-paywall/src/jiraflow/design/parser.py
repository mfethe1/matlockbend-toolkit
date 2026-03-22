# SPDX-License-Identifier: MIT
"""
Design File Parser

Parses design files from various formats and sources into a
unified representation for analysis and ticket generation.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4


class DesignSource(str, Enum):
    """Supported design sources."""

    FIGMA = "figma"
    SKETCH = "sketch"
    ADOBE_XD = "adobe_xd"
    IMAGE = "image"  # PNG, JPG, etc.
    PDF = "pdf"
    URL = "url"


class NodeType(str, Enum):
    """Types of design nodes."""

    FRAME = "frame"
    GROUP = "group"
    COMPONENT = "component"
    INSTANCE = "instance"
    TEXT = "text"
    RECTANGLE = "rectangle"
    ELLIPSE = "ellipse"
    LINE = "line"
    VECTOR = "vector"
    IMAGE = "image"
    SLICE = "slice"
    SECTION = "section"
    UNKNOWN = "unknown"


@dataclass
class BoundingBox:
    """Bounding box for a design element."""

    x: float
    y: float
    width: float
    height: float

    @property
    def center(self) -> tuple[float, float]:
        """Get center point."""
        return (self.x + self.width / 2, self.y + self.height / 2)

    @property
    def area(self) -> float:
        """Get area."""
        return self.width * self.height

    def contains(self, other: BoundingBox) -> bool:
        """Check if this box contains another."""
        return (
            self.x <= other.x
            and self.y <= other.y
            and (self.x + self.width) >= (other.x + other.width)
            and (self.y + self.height) >= (other.y + other.height)
        )

    def overlaps(self, other: BoundingBox) -> bool:
        """Check if boxes overlap."""
        return not (
            self.x + self.width < other.x
            or other.x + other.width < self.x
            or self.y + self.height < other.y
            or other.y + other.height < self.y
        )


@dataclass
class Color:
    """RGBA color."""

    r: float  # 0-1
    g: float
    b: float
    a: float = 1.0

    def to_hex(self) -> str:
        """Convert to hex string."""
        return f"#{int(self.r * 255):02x}{int(self.g * 255):02x}{int(self.b * 255):02x}"

    def to_rgba(self) -> str:
        """Convert to rgba() string."""
        return f"rgba({int(self.r * 255)}, {int(self.g * 255)}, {int(self.b * 255)}, {self.a})"


@dataclass
class TextStyle:
    """Text styling information."""

    font_family: str
    font_size: float
    font_weight: int = 400
    line_height: float | None = None
    letter_spacing: float = 0
    text_align: str = "left"
    text_decoration: str | None = None
    color: Color | None = None


@dataclass
class DesignStyle:
    """Design element styling."""

    background_color: Color | None = None
    border_color: Color | None = None
    border_width: float = 0
    border_radius: float = 0
    opacity: float = 1.0
    shadow: dict[str, Any] | None = None
    blur: float = 0


@dataclass
class DesignNode:
    """A node in the design tree."""

    id: str
    name: str
    node_type: NodeType
    bounds: BoundingBox
    visible: bool = True
    locked: bool = False

    # Styling
    style: DesignStyle | None = None
    text_style: TextStyle | None = None

    # Content
    text_content: str | None = None
    image_url: str | None = None

    # Hierarchy
    children: list[DesignNode] = field(default_factory=list)
    parent_id: str | None = None

    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)

    def get_all_children(self) -> list[DesignNode]:
        """Get all descendant nodes recursively."""
        result = []
        for child in self.children:
            result.append(child)
            result.extend(child.get_all_children())
        return result

    def find_by_name(self, name: str) -> list[DesignNode]:
        """Find nodes by name (partial match)."""
        results = []
        if name.lower() in self.name.lower():
            results.append(self)
        for child in self.children:
            results.extend(child.find_by_name(name))
        return results

    def find_by_type(self, node_type: NodeType) -> list[DesignNode]:
        """Find nodes by type."""
        results = []
        if self.node_type == node_type:
            results.append(self)
        for child in self.children:
            results.extend(child.find_by_type(node_type))
        return results


@dataclass
class DesignComponent:
    """A reusable design component."""

    id: str
    name: str
    description: str | None = None

    # Component definition
    root_node: DesignNode | None = None
    variants: list[dict[str, Any]] = field(default_factory=list)

    # Documentation
    documentation_url: str | None = None

    # Usage tracking
    instance_count: int = 0
    instance_locations: list[str] = field(default_factory=list)


@dataclass
class DesignFrame:
    """A top-level frame/artboard in the design."""

    id: str
    name: str
    bounds: BoundingBox
    root_node: DesignNode

    # Frame metadata
    flow_starting_point: bool = False
    device_type: str | None = None  # "mobile", "tablet", "desktop", etc.
    background_color: Color | None = None

    # Export settings
    export_settings: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class DesignFile:
    """Parsed design file."""

    id: UUID
    name: str
    source: DesignSource
    source_url: str | None = None

    # Content
    frames: list[DesignFrame] = field(default_factory=list)
    components: list[DesignComponent] = field(default_factory=list)

    # File metadata
    version: str | None = None
    last_modified: datetime | None = None
    thumbnail_url: str | None = None

    # Design system
    colors: list[Color] = field(default_factory=list)
    text_styles: list[TextStyle] = field(default_factory=list)

    # Raw data
    raw_data: dict[str, Any] | None = None

    def get_all_nodes(self) -> list[DesignNode]:
        """Get all nodes from all frames."""
        nodes = []
        for frame in self.frames:
            nodes.append(frame.root_node)
            nodes.extend(frame.root_node.get_all_children())
        return nodes

    def get_text_nodes(self) -> list[DesignNode]:
        """Get all text nodes."""
        return [n for n in self.get_all_nodes() if n.node_type == NodeType.TEXT]

    def get_image_nodes(self) -> list[DesignNode]:
        """Get all image nodes."""
        return [n for n in self.get_all_nodes() if n.node_type == NodeType.IMAGE]


class BaseDesignParser(ABC):
    """Base class for design file parsers."""

    @abstractmethod
    def can_parse(self, source: DesignSource, data: Any) -> bool:
        """Check if this parser can handle the source."""
        pass

    @abstractmethod
    async def parse(self, data: Any, source_url: str | None = None) -> DesignFile:
        """Parse design data into DesignFile."""
        pass


class DesignParser:
    """
    Multi-format design file parser.

    Supports:
    - Figma (via API or JSON export)
    - Sketch (via JSON export)
    - Adobe XD (via JSON export)
    - Images (via AI analysis)
    """

    def __init__(self) -> None:
        self._parsers: list[BaseDesignParser] = []

    def register_parser(self, parser: BaseDesignParser) -> None:
        """Register a parser implementation."""
        self._parsers.append(parser)

    async def parse_url(self, url: str) -> DesignFile:
        """Parse design from URL (Figma link, etc.)."""
        # Detect source from URL
        source = self._detect_source_from_url(url)

        # Would fetch and parse based on source
        # Placeholder implementation
        return DesignFile(
            id=uuid4(),
            name="Design from URL",
            source=source,
            source_url=url,
        )

    async def parse_file(
        self,
        file_path: Path | str,
        source: DesignSource | None = None,
    ) -> DesignFile:
        """Parse design from local file."""
        path = Path(file_path)

        # Auto-detect source from extension
        if source is None:
            source = self._detect_source_from_extension(path.suffix)

        # Read and parse file
        content = path.read_bytes()

        return await self.parse_bytes(content, source, path.name)

    async def parse_bytes(
        self,
        data: bytes,
        source: DesignSource,
        filename: str = "unknown",
    ) -> DesignFile:
        """Parse design from bytes."""
        # Try JSON formats first
        if source in (DesignSource.FIGMA, DesignSource.SKETCH, DesignSource.ADOBE_XD):
            try:
                json_data = json.loads(data.decode("utf-8"))
                return await self._parse_json(json_data, source, filename)
            except (json.JSONDecodeError, UnicodeDecodeError):
                pass

        # Try image parsing
        if source == DesignSource.IMAGE:
            return await self._parse_image(data, filename)

        # Fallback: create basic structure
        return DesignFile(
            id=uuid4(),
            name=filename,
            source=source,
        )

    async def parse_figma_json(self, json_data: dict[str, Any]) -> DesignFile:
        """Parse Figma JSON export."""
        return await self._parse_figma_structure(json_data)

    async def _parse_json(
        self,
        data: dict[str, Any],
        source: DesignSource,
        filename: str,
    ) -> DesignFile:
        """Parse JSON-based design format."""
        if source == DesignSource.FIGMA:
            return await self._parse_figma_structure(data)
        elif source == DesignSource.SKETCH:
            return await self._parse_sketch_structure(data)
        elif source == DesignSource.ADOBE_XD:
            return await self._parse_xd_structure(data)

        return DesignFile(
            id=uuid4(),
            name=filename,
            source=source,
            raw_data=data,
        )

    async def _parse_figma_structure(
        self,
        data: dict[str, Any],
    ) -> DesignFile:
        """Parse Figma document structure."""
        document = data.get("document", {})
        name = data.get("name", "Figma Design")

        frames: list[DesignFrame] = []
        components: list[DesignComponent] = []

        # Parse pages and frames
        for page in document.get("children", []):
            if page.get("type") == "CANVAS":
                for child in page.get("children", []):
                    if child.get("type") == "FRAME":
                        frame = self._parse_figma_frame(child)
                        frames.append(frame)

        # Parse components
        for comp_id, comp_data in data.get("components", {}).items():
            component = DesignComponent(
                id=comp_id,
                name=comp_data.get("name", "Unknown"),
                description=comp_data.get("description"),
            )
            components.append(component)

        # Extract styles
        colors = self._extract_figma_colors(data.get("styles", {}))
        text_styles = self._extract_figma_text_styles(data.get("styles", {}))

        return DesignFile(
            id=uuid4(),
            name=name,
            source=DesignSource.FIGMA,
            frames=frames,
            components=components,
            colors=colors,
            text_styles=text_styles,
            version=data.get("version"),
            last_modified=datetime.fromisoformat(data["lastModified"])
            if data.get("lastModified")
            else None,
            thumbnail_url=data.get("thumbnailUrl"),
            raw_data=data,
        )

    def _parse_figma_frame(self, data: dict[str, Any]) -> DesignFrame:
        """Parse a Figma frame."""
        bounds = self._parse_figma_bounds(data)
        root_node = self._parse_figma_node(data)

        return DesignFrame(
            id=data.get("id", ""),
            name=data.get("name", "Frame"),
            bounds=bounds,
            root_node=root_node,
            background_color=self._parse_figma_color(data.get("backgroundColor")),
        )

    def _parse_figma_node(
        self,
        data: dict[str, Any],
        parent_id: str | None = None,
    ) -> DesignNode:
        """Parse a Figma node recursively."""
        node_type = self._figma_type_to_node_type(data.get("type", ""))
        bounds = self._parse_figma_bounds(data)

        # Parse children
        children = []
        for child_data in data.get("children", []):
            child = self._parse_figma_node(child_data, data.get("id"))
            children.append(child)

        # Parse styles
        style = self._parse_figma_style(data)
        text_style = self._parse_figma_text_style(data) if node_type == NodeType.TEXT else None

        return DesignNode(
            id=data.get("id", ""),
            name=data.get("name", ""),
            node_type=node_type,
            bounds=bounds,
            visible=data.get("visible", True),
            locked=data.get("locked", False),
            style=style,
            text_style=text_style,
            text_content=data.get("characters"),
            children=children,
            parent_id=parent_id,
            metadata={"figma_type": data.get("type")},
        )

    def _parse_figma_bounds(self, data: dict[str, Any]) -> BoundingBox:
        """Parse Figma absolute bounding box."""
        box = data.get("absoluteBoundingBox", {})
        return BoundingBox(
            x=box.get("x", 0),
            y=box.get("y", 0),
            width=box.get("width", 0),
            height=box.get("height", 0),
        )

    def _parse_figma_color(self, data: dict[str, Any] | None) -> Color | None:
        """Parse Figma color."""
        if not data:
            return None
        return Color(
            r=data.get("r", 0),
            g=data.get("g", 0),
            b=data.get("b", 0),
            a=data.get("a", 1),
        )

    def _parse_figma_style(self, data: dict[str, Any]) -> DesignStyle:
        """Parse Figma style properties."""
        fills = data.get("fills", [])
        strokes = data.get("strokes", [])

        bg_color = None
        if fills:
            for fill in fills:
                if fill.get("visible", True) and fill.get("type") == "SOLID":
                    bg_color = self._parse_figma_color(fill.get("color"))
                    break

        border_color = None
        border_width = 0
        if strokes:
            for stroke in strokes:
                if stroke.get("visible", True) and stroke.get("type") == "SOLID":
                    border_color = self._parse_figma_color(stroke.get("color"))
                    border_width = data.get("strokeWeight", 1)
                    break

        return DesignStyle(
            background_color=bg_color,
            border_color=border_color,
            border_width=border_width,
            border_radius=data.get("cornerRadius", 0),
            opacity=data.get("opacity", 1),
        )

    def _parse_figma_text_style(self, data: dict[str, Any]) -> TextStyle | None:
        """Parse Figma text style."""
        style_data = data.get("style", {})
        if not style_data:
            return None

        fills = data.get("fills", [])
        color = None
        if fills:
            for fill in fills:
                if fill.get("visible", True) and fill.get("type") == "SOLID":
                    color = self._parse_figma_color(fill.get("color"))
                    break

        return TextStyle(
            font_family=style_data.get("fontFamily", "Inter"),
            font_size=style_data.get("fontSize", 14),
            font_weight=style_data.get("fontWeight", 400),
            line_height=style_data.get("lineHeightPx"),
            letter_spacing=style_data.get("letterSpacing", 0),
            text_align=style_data.get("textAlignHorizontal", "LEFT").lower(),
            color=color,
        )

    def _figma_type_to_node_type(self, figma_type: str) -> NodeType:
        """Convert Figma type to NodeType."""
        type_map = {
            "FRAME": NodeType.FRAME,
            "GROUP": NodeType.GROUP,
            "COMPONENT": NodeType.COMPONENT,
            "COMPONENT_SET": NodeType.COMPONENT,
            "INSTANCE": NodeType.INSTANCE,
            "TEXT": NodeType.TEXT,
            "RECTANGLE": NodeType.RECTANGLE,
            "ELLIPSE": NodeType.ELLIPSE,
            "LINE": NodeType.LINE,
            "VECTOR": NodeType.VECTOR,
            "BOOLEAN_OPERATION": NodeType.VECTOR,
            "REGULAR_POLYGON": NodeType.VECTOR,
            "STAR": NodeType.VECTOR,
            "SLICE": NodeType.SLICE,
            "SECTION": NodeType.SECTION,
        }
        return type_map.get(figma_type, NodeType.UNKNOWN)

    def _extract_figma_colors(self, styles: dict[str, Any]) -> list[Color]:
        """Extract colors from Figma styles."""
        colors = []
        for _style_id, style_data in styles.items():
            if style_data.get("styleType") == "FILL":
                # Would need to resolve style to get actual color
                pass
        return colors

    def _extract_figma_text_styles(self, styles: dict[str, Any]) -> list[TextStyle]:
        """Extract text styles from Figma styles."""
        text_styles = []
        for _style_id, style_data in styles.items():
            if style_data.get("styleType") == "TEXT":
                # Would need to resolve style to get actual text properties
                pass
        return text_styles

    async def _parse_sketch_structure(
        self,
        data: dict[str, Any],
    ) -> DesignFile:
        """Parse Sketch document structure."""
        # Sketch JSON parsing would go here
        return DesignFile(
            id=uuid4(),
            name=data.get("name", "Sketch Design"),
            source=DesignSource.SKETCH,
            raw_data=data,
        )

    async def _parse_xd_structure(
        self,
        data: dict[str, Any],
    ) -> DesignFile:
        """Parse Adobe XD document structure."""
        # XD JSON parsing would go here
        return DesignFile(
            id=uuid4(),
            name=data.get("name", "XD Design"),
            source=DesignSource.ADOBE_XD,
            raw_data=data,
        )

    async def _parse_image(
        self,
        data: bytes,
        filename: str,
    ) -> DesignFile:
        """Parse image file using AI analysis."""
        # Would use vision AI to analyze the image
        # and detect UI components
        return DesignFile(
            id=uuid4(),
            name=filename,
            source=DesignSource.IMAGE,
        )

    def _detect_source_from_url(self, url: str) -> DesignSource:
        """Detect design source from URL."""
        url_lower = url.lower()
        if "figma.com" in url_lower:
            return DesignSource.FIGMA
        elif "sketch.cloud" in url_lower:
            return DesignSource.SKETCH
        return DesignSource.URL

    def _detect_source_from_extension(self, extension: str) -> DesignSource:
        """Detect design source from file extension."""
        ext_map = {
            ".fig": DesignSource.FIGMA,
            ".sketch": DesignSource.SKETCH,
            ".xd": DesignSource.ADOBE_XD,
            ".png": DesignSource.IMAGE,
            ".jpg": DesignSource.IMAGE,
            ".jpeg": DesignSource.IMAGE,
            ".pdf": DesignSource.PDF,
        }
        return ext_map.get(extension.lower(), DesignSource.IMAGE)
