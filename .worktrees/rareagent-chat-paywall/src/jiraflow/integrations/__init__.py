"""
JiraFlow Integration Layer
Connectors for Jira, GitHub, GitLab, Azure DevOps, Linear, and Asana.
"""

from jiraflow.integrations.adf_converter import (
    ADFToMarkdown,
    MarkdownToADF,
    adf_to_markdown,
    markdown_to_adf,
)
from jiraflow.integrations.asana import (
    AsanaAuthError,
    AsanaClient,
    AsanaError,
    AsanaNotFoundError,
    AsanaRateLimitError,
    get_asana_client,
)
from jiraflow.integrations.asana import (
    Story as AsanaStory,
)
from jiraflow.integrations.asana import (
    Task as AsanaTask,
)
from jiraflow.integrations.azure_devops import (
    AzureDevOpsAuthError,
    AzureDevOpsClient,
    AzureDevOpsError,
    AzureDevOpsNotFoundError,
    AzureDevOpsRateLimitError,
    WorkItem,
    get_azure_devops_client,
)
from jiraflow.integrations.azure_devops import (
    PullRequest as AzureDevOpsPullRequest,
)
from jiraflow.integrations.github import (
    GitHubAppAuth,
    GitHubBranch,
    GitHubClient,
    GitHubCommit,
    GitHubPullRequest,
    GitHubRepository,
    GitHubWebhookHandler,
)
from jiraflow.integrations.jira import (
    JiraClient,
    JiraCloudResource,
    JiraComment,
    JiraIssue,
    JiraOAuthTokens,
    JiraProject,
    JiraTransition,
    JiraUser,
    JiraWebhookHandler,
)
from jiraflow.integrations.linear import (
    Comment as LinearComment,
)
from jiraflow.integrations.linear import (
    Issue as LinearIssue,
)
from jiraflow.integrations.linear import (
    LinearAuthError,
    LinearClient,
    LinearError,
    LinearNotFoundError,
    LinearRateLimitError,
    get_linear_client,
)
from jiraflow.integrations.slack_notifications import send_slack_notification

__all__ = [
    # ADF Converter
    "ADFToMarkdown",
    "MarkdownToADF",
    "adf_to_markdown",
    "markdown_to_adf",
    # Jira Models
    "JiraOAuthTokens",
    "JiraCloudResource",
    "JiraUser",
    "JiraProject",
    "JiraIssue",
    "JiraComment",
    "JiraTransition",
    # Jira Clients
    "JiraClient",
    "JiraWebhookHandler",
    # GitHub Models
    "GitHubRepository",
    "GitHubPullRequest",
    "GitHubBranch",
    "GitHubCommit",
    # GitHub Clients
    "GitHubAppAuth",
    "GitHubClient",
    "GitHubWebhookHandler",
    # Azure DevOps
    "AzureDevOpsClient",
    "AzureDevOpsError",
    "AzureDevOpsAuthError",
    "AzureDevOpsNotFoundError",
    "AzureDevOpsRateLimitError",
    "WorkItem",
    "AzureDevOpsPullRequest",
    "get_azure_devops_client",
    # Linear
    "LinearClient",
    "LinearError",
    "LinearAuthError",
    "LinearNotFoundError",
    "LinearRateLimitError",
    "LinearIssue",
    "LinearComment",
    "get_linear_client",
    # Asana
    "AsanaClient",
    "AsanaError",
    "AsanaAuthError",
    "AsanaNotFoundError",
    "AsanaRateLimitError",
    "AsanaTask",
    "AsanaStory",
    "get_asana_client",
    "send_slack_notification",
]
