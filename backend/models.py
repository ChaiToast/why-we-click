"""Pydantic response schemas for FastAPI GTM Engine."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel


class OutboundLink(BaseModel):
    url: str
    domain: str
    path: str = ""
    utm_params: dict[str, str] = {}
    is_affiliate_or_utm: bool = False
    inferred_entity: str | None = None


class IntegrationRecord(BaseModel):
    id: int | None = None
    video_id: str
    entity_slug: str
    entity_name: str
    ownership_type: str
    placement_format: str
    start_sec: float | None = None
    end_sec: float | None = None
    pct_runtime: float | None = None
    airtime_sec: float = 0.0
    confidence: float = 0.0
    detection_source: str | None = None
    evidence_text: str | None = None
    hook_notes: str | None = None


class VideoSummary(BaseModel):
    video_id: str
    channel: str
    title: str
    upload_date: str | None = None
    duration: int = 0
    view_count: int = 0
    like_count: int = 0
    comment_count: int = 0
    thumbnail_url: str | None = None
    has_transcript: bool = False
    rolling_median_views: float | None = None
    like_to_view_ratio: float | None = None
    rpi_views: float | None = None
    rpi_engagement: float | None = None
    composite_rpi: float | None = None
    monetization_class: str = "zero_ads"
    integration_count: int = 0
    primary_venture_slug: str | None = None
    primary_placement_format: str | None = None
    integrations: list[IntegrationRecord] = []


class TranscriptSegment(BaseModel):
    segment_idx: int
    start_sec: float
    end_sec: float
    text: str


class VideoDetail(VideoSummary):
    description: str = ""
    tags: list[str] = []
    chapters: list[dict[str, Any]] = []
    outbound_links: list[OutboundLink] = []
    transcript: list[TranscriptSegment] = []


class OverviewResponse(BaseModel):
    total_videos: int
    total_views: int
    total_likes: int
    videos_with_transcript: int
    total_integrations: int
    monetization_breakdown: dict[str, int]
    rpi_comparison: dict[str, Any]
    top_entities: list[dict[str, Any]]
    timeline_points: list[VideoSummary]


class VentureSummary(BaseModel):
    slug: str
    name: str
    category: str
    ownership_type: str
    launch_date: str | None = None
    status: str | None = None
    summary: str | None = None
    key_metrics: dict[str, Any] = {}
    video_count: int = 0
    total_views_exposed: int = 0
    avg_rpi_views: float | None = None
    milestone_count: int = 0
    placement_formats: dict[str, int] = {}


class VentureDetail(VentureSummary):
    milestones: list[dict[str, Any]] = []
    integrations: list[dict[str, Any]] = []


class SearchHit(BaseModel):
    video_id: str
    title: str
    upload_date: str | None = None
    channel: str
    start_sec: float
    end_sec: float
    snippet: str
    score: float
    match_type: str
    entities: list[str] = []
