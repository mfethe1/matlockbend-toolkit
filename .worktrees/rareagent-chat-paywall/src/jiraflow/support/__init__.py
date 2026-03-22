# SPDX-License-Identifier: MIT
"""
JiraFlow AI Support Triage System

Enterprise-grade AI-powered support system that provides:
- Intelligent ticket routing and prioritization
- Self-service knowledge base with semantic search
- Automated first-line support responses
- Escalation management with SLA tracking
- Customer satisfaction prediction
- Support analytics and insights

This module enables JiraFlow to provide its own AI-powered support,
demonstrating the capabilities of the platform while reducing support costs.
"""

from jiraflow.support.analytics import (
    AgentPerformance,
    BottleneckDetection,
    SupportAnalytics,
    SupportMetrics,
    TimeGranularity,
    TrendAnalysis,
)
from jiraflow.support.analytics import (
    MetricType as SupportMetricType,
)
from jiraflow.support.escalation import (
    EscalationEvent,
    EscalationManager,
    EscalationRule,
    EscalationStatus,
    EscalationTicket,
    EscalationTier,
    EscalationTrigger,
    SLADefinition,
)
from jiraflow.support.knowledge_base import (
    ArticleCategory,
    ArticleFeedback,
    ArticleSection,
    ArticleStatus,
    ArticleVersion,
    KnowledgeArticle,
    KnowledgeBase,
    RelatedArticle,
)
from jiraflow.support.knowledge_base import (
    SearchQuery as KBSearchQuery,
)
from jiraflow.support.knowledge_base import (
    SearchResult as KBSearchResult,
)
from jiraflow.support.satisfaction import (
    SatisfactionFactors,
    SatisfactionPredictor,
    SatisfactionScore,
    SatisfactionTrend,
)
from jiraflow.support.triage import (
    CustomerContext,
    SentimentAnalysis,
    SimilarTicket,
    SuggestedResponse,
    SupportTriageEngine,
    TriageAction,
    TriageCategory,
    TriagePriority,
    TriageResult,
    TriageRule,
)
from jiraflow.support.virtual_agent import (
    AgentAction,
    AgentResponse,
    ConversationContext,
    ConversationMessage,
    ConversationState,
    IntentType,
    MessageIntent,
    ResponseConfidence,
    VirtualSupportAgent,
)

__all__ = [
    # Knowledge Base
    "ArticleCategory",
    "ArticleFeedback",
    "ArticleSection",
    "ArticleStatus",
    "ArticleVersion",
    "KBSearchQuery",
    "KBSearchResult",
    "KnowledgeArticle",
    "KnowledgeBase",
    "RelatedArticle",
    # Triage
    "CustomerContext",
    "SentimentAnalysis",
    "SimilarTicket",
    "SuggestedResponse",
    "SupportTriageEngine",
    "TriageAction",
    "TriageCategory",
    "TriagePriority",
    "TriageResult",
    "TriageRule",
    # Virtual Agent
    "VirtualSupportAgent",
    "ConversationContext",
    "ConversationMessage",
    "ConversationState",
    "AgentAction",
    "AgentResponse",
    "IntentType",
    "MessageIntent",
    "ResponseConfidence",
    # Escalation
    "EscalationEvent",
    "EscalationManager",
    "EscalationRule",
    "EscalationStatus",
    "EscalationTicket",
    "EscalationTier",
    "EscalationTrigger",
    "SLADefinition",
    # Satisfaction
    "SatisfactionFactors",
    "SatisfactionPredictor",
    "SatisfactionScore",
    "SatisfactionTrend",
    # Analytics
    "AgentPerformance",
    "BottleneckDetection",
    "SupportAnalytics",
    "SupportMetrics",
    "SupportMetricType",
    "TimeGranularity",
    "TrendAnalysis",
]
