# Reddit Launch Draft

**Subreddits:** r/jira, r/devops, r/SaaS, r/SideProject
**Title:** I built an AI agent that manages my Jira tickets so I don't have to.

**Body:**

I love coding. I hate updating Jira tickets.

Every morning, it's the same routine: "What's the status of ticket X?", "Did you move ticket Y to QA?", "Please add a comment about the API change."

It breaks my flow. So I built **IssueFlow (JiraFlow)** to do it for me.

It's an AI agent that listens to my Git commits, PRs, and Slack chatter, then updates the relevant tickets automatically.

It doesn't just "sync" status. It actually understands context.
- "Fixed the login bug" commit -> Moves ticket to QA, adds comment "Fixed in commit hash..."
- "This is blocked by the API team" in Slack -> Flags ticket as Blocked, adds comment.

It's basically a PM that doesn't ask "what's the status of this?" every morning.

I'm opening up the staging beta today. I'm looking for 10 engineering teams to break it.

**The Staging Beta is live here:** [Link to Staging](https://issueflow.ai) <!-- TODO: Replace with Railway URL if domain not active -->

**What you get:**
- Full AI automation for your Jira project.
- No more manual status updates.
- 50% discount on the paid plan when we launch (for beta testers).

**Feedback wanted:**
- Does it hallucinate updates?
- Is the setup annoying?
- What's missing?

Let me know what you think!

---

**Comment Strategy:**
- Respond to every comment within 1 hour.
- Be humble ("It's still early beta").
- Ask for specific feedback ("Did the GitHub integration work for you?").
