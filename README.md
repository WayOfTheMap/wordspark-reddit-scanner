# wordspark-reddit-scanner

A small, **read-only** personal script that searches public posts in writing-related
subreddits and saves matching threads to a local JSON file for my own morning review.

I'm the founder of [WordSpark](https://wordspark.io), a story-organization tool for fiction
authors. I use this scanner to find public conversations where writers are asking for the
kind of tool I build, so I can read those threads and — where genuinely relevant — reply
personally from my own account in the normal Reddit interface.

## What it does
- Authenticates via Reddit's official OAuth API (script app, my own credentials)
- Searches a fixed list of writing subreddits for phrases like "story bible",
  "keep track of characters", "scrivener alternative"
- Saves matching post metadata (title, text, permalink) to a local file
- Fetches subreddit rules once a week so I can respect each community's self-promotion policies

## What it never does
- No posting, commenting, voting, or messaging — the API access is 100% read-only
- No automation of any account activity; all participation is me, manually
- No data retention beyond my personal review, no redistribution, no AI training
- ~1 request/second while running, a few hundred requests per day total

## Usage
Credentials live in a local `.env` (never committed). Run: `python3 reddit_collect.py`
