"""AI content generation using Anthropic Claude."""
import os
from typing import List, Dict, Any, Optional
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()


class AIContentGenerator:
    """Generate social media content using Claude."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize AI generator.
        
        Args:
            api_key: Anthropic API key (optional, will use env var if not provided)
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        
        # Only initialize if API key is available
        if self.api_key:
            self.client = Anthropic(api_key=self.api_key)
        else:
            self.client = None
            print("Warning: ANTHROPIC_API_KEY not set. AI generation disabled.")
    
    async def generate_tweet(
        self,
        topic: str,
        tone: str = "professional",
        context: Optional[str] = None,
        max_length: int = 280
    ) -> Dict[str, Any]:
        """
        Generate a tweet using Claude.
        
        Args:
            topic: What the tweet should be about
            tone: Tone of the tweet (professional, casual, witty, etc.)
            context: Additional context or requirements
            max_length: Maximum character length (default 280)
        
        Returns:
            Dictionary with generated content and metadata
        """
        if not self.client:
            return {
                "error": "AI generation not available (ANTHROPIC_API_KEY not set)",
                "fallback": f"Tweet about {topic} - {tone} tone"
            }
        
        try:
            prompt = f"""Generate a {tone} tweet about: {topic}

Requirements:
- Maximum {max_length} characters
- Engaging and authentic
- Include relevant hashtags if appropriate
- No quotes around the tweet
{f"- Additional context: {context}" if context else ""}

Return ONLY the tweet text, nothing else."""

            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=200,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            
            generated_text = message.content[0].text.strip()
            
            # Ensure it's within length limit
            if len(generated_text) > max_length:
                generated_text = generated_text[:max_length-3] + "..."
            
            return {
                "content": generated_text,
                "length": len(generated_text),
                "topic": topic,
                "tone": tone,
                "model": "claude-3-5-sonnet-20241022"
            }
            
        except Exception as e:
            return {
                "error": f"AI generation failed: {str(e)}",
                "fallback": f"Error generating content for: {topic}"
            }
    
    async def analyze_tweet_performance(
        self,
        tweets: List[Dict[str, Any]],
        max_tweets: int = 10
    ) -> Dict[str, Any]:
        """
        Analyze tweet performance and generate insights.
        
        Args:
            tweets: List of tweets with engagement metrics
            max_tweets: Maximum number of tweets to analyze
        
        Returns:
            Dictionary with insights and recommendations
        """
        if not self.client:
            return {
                "error": "AI analysis not available (ANTHROPIC_API_KEY not set)"
            }
        
        if not tweets:
            return {"error": "No tweets provided for analysis"}
        
        try:
            # Prepare tweet summary for analysis
            tweet_summary = []
            for i, tweet in enumerate(tweets[:max_tweets]):
                metrics = tweet.get("metrics", {})
                tweet_summary.append(
                    f"Tweet {i+1}: \"{tweet.get('text', '')}\" | "
                    f"Likes: {metrics.get('likes', 0)}, "
                    f"Retweets: {metrics.get('retweets', 0)}, "
                    f"Replies: {metrics.get('replies', 0)}"
                )
            
            prompt = f"""Analyze these recent tweets and their engagement metrics:

{chr(10).join(tweet_summary)}

Provide:
1. Key patterns in high-performing content
2. Recommendations for future content
3. Best practices identified
4. Content themes that resonate

Be concise and actionable."""

            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=500,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            
            analysis = message.content[0].text.strip()
            
            return {
                "analysis": analysis,
                "tweets_analyzed": len(tweets[:max_tweets]),
                "model": "claude-3-5-sonnet-20241022"
            }
            
        except Exception as e:
            return {
                "error": f"Analysis failed: {str(e)}"
            }
    
    async def generate_content_ideas(
        self,
        topic: str,
        count: int = 5,
        platform: str = "twitter"
    ) -> Dict[str, Any]:
        """
        Generate multiple content ideas for a topic.
        
        Args:
            topic: Main topic or theme
            count: Number of ideas to generate
            platform: Target platform (twitter, linkedin, etc.)
        
        Returns:
            Dictionary with list of content ideas
        """
        if not self.client:
            return {
                "error": "AI generation not available (ANTHROPIC_API_KEY not set)"
            }
        
        try:
            prompt = f"""Generate {count} unique content ideas about: {topic}

Platform: {platform}
Format: Return a numbered list of {count} content ideas.
Each idea should be:
- Specific and actionable
- Suitable for {platform}
- Engaging and valuable

Just the list, no extra commentary."""

            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=400,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            
            ideas_text = message.content[0].text.strip()
            
            # Parse numbered list into array
            ideas = [
                line.strip() 
                for line in ideas_text.split('\n') 
                if line.strip() and any(line.strip().startswith(str(i)) for i in range(1, count+2))
            ]
            
            return {
                "topic": topic,
                "platform": platform,
                "ideas": ideas,
                "count": len(ideas),
                "model": "claude-3-5-sonnet-20241022"
            }
            
        except Exception as e:
            return {
                "error": f"Idea generation failed: {str(e)}"
            }
