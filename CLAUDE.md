# ClaudeVibeCode

Social media content agent with iterative multi-pass refinement.

## Auto-Trigger Rule

Whenever a user requests social media copy, posts, threads, or content for any ADI Chain ecosystem account (ADIChain_, ADI_Foundation, AndreyLazorenko, Plasma), use the `/adi-content` skill. The skill runs the `generate_iterative` pipeline which automatically scores, reviews, and refines drafts through multiple passes until quality converges. Do NOT deliver a first draft — always run the full refinement loop.
