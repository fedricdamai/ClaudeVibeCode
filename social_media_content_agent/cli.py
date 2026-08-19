from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from social_media_content_agent.agent import ContentAgent


def cmd_ingest(agent: ContentAgent, args: argparse.Namespace) -> None:
    if args.posts_file:
        profile = agent.ingest_posts_from_file(
            username=args.username,
            platform=args.platform,
            posts_file=args.posts_file,
            bio=args.bio or "",
            niche=args.niche or "",
            brand_voice=args.brand_voice or "",
            target_audience=args.target_audience or "",
        )
    elif args.profile_json:
        profile = agent.ingest_profile(args.profile_json)
    else:
        print("Error: provide either --profile-json or --posts-file", file=sys.stderr)
        sys.exit(1)

    print(f"Ingested profile: @{profile.username} on {profile.platform}")
    print(f"  Posts: {len(profile.posts)}")
    print(f"  Bio: {profile.bio[:80]}..." if len(profile.bio) > 80 else f"  Bio: {profile.bio}")


def cmd_train(agent: ContentAgent, args: argparse.Namespace) -> None:
    print(f"Analyzing @{args.username} on {args.platform}...")
    style = agent.train(args.username, args.platform)
    print(f"\nStyle profile learned for @{style.username}:")
    print(f"  Tone: {style.tone[:120]}..." if len(style.tone) > 120 else f"  Tone: {style.tone}")
    print(f"  Topics: {', '.join(style.topics[:5])}")
    print(f"  Brand Personality: {style.brand_personality[:120]}")
    print(f"\nFull analysis saved. Use 'show-style' to view the complete profile.")


def cmd_generate(agent: ContentAgent, args: argparse.Namespace) -> None:
    def on_iteration(result):
        s = result.scores
        print(
            f"  Pass {result.iteration}: "
            f"overall={s.get('overall_score','?')}/10 "
            f"hook={s.get('hook_score','?')}/10 "
            f"[{s.get('verdict','?')}]"
        )

    if args.no_refine:
        posts = agent.generate(
            username=args.username,
            platform=args.platform,
            brief=args.brief,
            count=args.count,
            target_platform=args.target_platform,
            instructions=args.instructions or "",
        )
    else:
        print(f"Generating with iterative refinement (up to {args.max_iterations} passes)...")
        posts = agent.generate_iterative(
            username=args.username,
            platform=args.platform,
            brief=args.brief,
            count=args.count,
            target_platform=args.target_platform,
            instructions=args.instructions or "",
            max_iterations=args.max_iterations,
            target_score=args.target_score,
            on_iteration=on_iteration,
        )

    for i, post in enumerate(posts, 1):
        print(f"\n{'='*60}")
        print(f"Post {i} ({post.content_type}) — {post.platform}")
        print(f"{'='*60}")
        print(post.text)
        if post.hashtags:
            print(f"\nHashtags: {' '.join('#' + h for h in post.hashtags)}")
        if post.notes:
            print(f"\nNotes: {post.notes}")

    if args.output:
        output_data = [p.model_dump() for p in posts]
        Path(args.output).write_text(json.dumps(output_data, indent=2))
        print(f"\nSaved to {args.output}")


def cmd_show_style(agent: ContentAgent, args: argparse.Namespace) -> None:
    style = agent.get_style(args.username, args.platform)
    if style is None:
        print(f"No style profile found for @{args.username} on {args.platform}", file=sys.stderr)
        sys.exit(1)

    if args.raw:
        print(style.raw_analysis)
    else:
        print(f"Style Profile: @{style.username} on {style.platform}")
        print(f"\n--- First Line Hook Patterns ---\n{style.hook_patterns}")
        print(f"\n--- Tone ---\n{style.tone}")
        print(f"\n--- Topics ---\n{chr(10).join('- ' + t for t in style.topics)}")
        print(f"\n--- Vocabulary Style ---\n{style.vocabulary_style}")
        print(f"\n--- Hashtag Strategy ---\n{style.hashtag_strategy}")
        print(f"\n--- Content Patterns ---\n{style.content_patterns}")
        print(f"\n--- Posting Format ---\n{style.posting_format}")
        print(f"\n--- Engagement Insights ---\n{style.engagement_insights}")
        print(f"\n--- Brand Personality ---\n{style.brand_personality}")


def cmd_chat(agent: ContentAgent, args: argparse.Namespace) -> None:
    chat = agent.start_chat(
        username=args.username,
        platform=args.platform,
        review_enabled=not args.no_review,
    )

    review_status = "ON" if not args.no_review else "OFF"
    print(f"Chat started as @{args.username} on {args.platform} (style review: {review_status})")
    print("Every response is checked against your brand voice before you see it.")
    print("Type 'quit' or 'exit' to end. Type '/reset' to clear history.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit"):
            print("Goodbye!")
            break
        if user_input == "/reset":
            chat.reset()
            print("(conversation history cleared)\n")
            continue
        if user_input == "/toggle-review":
            chat.review_enabled = not chat.review_enabled
            status = "ON" if chat.review_enabled else "OFF"
            print(f"(style review: {status})\n")
            continue

        response = chat.send(user_input)
        print(f"\nAssistant: {response}\n")


def cmd_list(agent: ContentAgent, _args: argparse.Namespace) -> None:
    profiles = agent.list_profiles()
    trained = agent.list_trained()
    trained_set = set(trained)

    if not profiles:
        print("No profiles ingested yet.")
        return

    print(f"{'Username':<20} {'Platform':<12} {'Trained'}")
    print("-" * 44)
    for username, platform in profiles:
        is_trained = "yes" if (username, platform) in trained_set else "no"
        print(f"@{username:<19} {platform:<12} {is_trained}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="smca",
        description="Social Media Content Agent — learn from profiles, generate on-brand content",
    )
    parser.add_argument("--storage-dir", default="profiles", help="Directory for profile storage")
    parser.add_argument("--model", default="claude-opus-5", help="Claude model to use")
    parser.add_argument("--api-key", default=None, help="Anthropic API key (or set ANTHROPIC_API_KEY)")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # ingest
    p_ingest = subparsers.add_parser("ingest", help="Ingest a social media profile")
    p_ingest.add_argument("--profile-json", help="Path to a profile JSON file")
    p_ingest.add_argument("--posts-file", help="Path to a file with posts (one per line or JSON array)")
    p_ingest.add_argument("--username", help="Account username")
    p_ingest.add_argument("--platform", default="twitter", help="Platform name")
    p_ingest.add_argument("--bio", default="", help="Account bio")
    p_ingest.add_argument("--niche", default="", help="Content niche")
    p_ingest.add_argument("--brand-voice", default="", help="Self-described brand voice")
    p_ingest.add_argument("--target-audience", default="", help="Target audience description")

    # train
    p_train = subparsers.add_parser("train", help="Analyze a profile to learn its style")
    p_train.add_argument("username", help="Username to train on")
    p_train.add_argument("--platform", default="twitter", help="Platform name")

    # generate
    p_gen = subparsers.add_parser("generate", help="Generate content matching a trained profile")
    p_gen.add_argument("username", help="Username whose style to use")
    p_gen.add_argument("--platform", default="twitter", help="Source platform")
    p_gen.add_argument("--target-platform", default=None, help="Platform to generate for (defaults to source)")
    p_gen.add_argument("--brief", default="Create an engaging post on a topic that fits the brand.", help="Content brief")
    p_gen.add_argument("--count", type=int, default=1, help="Number of posts to generate")
    p_gen.add_argument("--instructions", default="", help="Additional generation instructions")
    p_gen.add_argument("--output", "-o", default=None, help="Save output to JSON file")
    p_gen.add_argument("--no-refine", action="store_true", help="Skip iterative refinement (single-pass only)")
    p_gen.add_argument("--max-iterations", type=int, default=5, help="Max refinement passes (default: 5)")
    p_gen.add_argument("--target-score", type=int, default=8, help="Target quality score 1-10 (default: 8)")

    # show-style
    p_style = subparsers.add_parser("show-style", help="Show learned style profile")
    p_style.add_argument("username", help="Username")
    p_style.add_argument("--platform", default="twitter", help="Platform")
    p_style.add_argument("--raw", action="store_true", help="Show raw analysis text")

    # chat
    p_chat = subparsers.add_parser("chat", help="Interactive chat with style-aware review")
    p_chat.add_argument("username", help="Username whose style to use")
    p_chat.add_argument("--platform", default="twitter", help="Platform")
    p_chat.add_argument("--no-review", action="store_true", help="Disable the style review gate (faster, single-pass)")

    # list
    subparsers.add_parser("list", help="List all ingested profiles")

    args = parser.parse_args()

    agent = ContentAgent(
        api_key=args.api_key,
        model=args.model,
        storage_dir=args.storage_dir,
    )

    commands = {
        "ingest": cmd_ingest,
        "train": cmd_train,
        "generate": cmd_generate,
        "chat": cmd_chat,
        "show-style": cmd_show_style,
        "list": cmd_list,
    }
    commands[args.command](agent, args)


if __name__ == "__main__":
    main()
