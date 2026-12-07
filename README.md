# OhSpotted for Hermes Agent

Company and hiring signals from public LinkedIn company pages and job posts for [Hermes Agent](https://hermes-agent.nousresearch.com), through the [OhSpotted](https://www.ohspotted.com) API.

- **Follow the accounts that matter to you**: the companies you sell to, your competitors, the companies you want to work with, and the job posts you care about.
- **Read what changed**: OhSpotted reads each page once a day and records the changes as signals: hiring started or stopped, a job opened, closed or changed, team size, a jump in followers, a new tagline, description or post.
- **Keep it tidy in conversation**: Hermes can add pages, pause or mute them, mark signals as seen and remove pages.

Pages are read once a day, never in real time. OhSpotted is an independent service, not affiliated with or endorsed by LinkedIn. It connects to no LinkedIn account, contacts nobody and only reads what is public.

## Contents

- [Install](#install)
- [How it works](#how-it-works)
- [Tools](#tools)
- [Signals](#signals)
- [Example prompts](#example-prompts)
- [Credits and errors](#credits-and-errors)
- [What it does on your machine](#what-it-does-on-your-machine)

## Install

```sh
hermes plugins install ohspotted
```

Hermes asks for `OHSPOTTED_API_KEY` during the install. Create a key in the **Connections** tab of the [OhSpotted dashboard](https://www.ohspotted.com/app#api); keys start with `spt_`.

Answer yes to `Enable 'ohspotted' now?`, or run `hermes plugins enable ohspotted` later. The tools join the `ohspotted` toolset, which is on by default; turn it on or off in `hermes tools` like any other toolset. They stay hidden from the model until the API key is set.

## How it works

Each tool is one HTTPS call to `https://www.ohspotted.com/api/v1`, authenticated with your key. OhSpotted reads every page on your list once a day and keeps what changed between two reads.

```
Hermes  ──tool call──▶  plugin  ──/api/v1/...──▶  ohspotted.com  ──one read a day──▶  public LinkedIn pages
        ◀──JSON──────          ◀──JSON──────────             ──daily email──▶  you
```

The tools themselves are free. Each daily read of a followed page uses credits: 3 for a company page, 1 for a job post.

This plugin follows company pages and job posts only: `ohspotted_follow_page` refuses a personal profile address before any request is made.

## Tools

| Tool | What it does | Input | Credits |
|---|---|---|---|
| `ohspotted_follow_page` | Adds a public LinkedIn company page (`linkedin.com/company/...`) or job post (`linkedin.com/jobs/view/...`) to your list. | `url` | 3 a day for a company page, 1 for a job post |
| `ohspotted_list_pages` | Your list, newest first, with each page's state and latest signal. `url` tells whether one page is on it; `kind` keeps only company pages or job posts. | none | free |
| `ohspotted_page` | One followed page: address, kind, state, latest signal. | `page_id` | free |
| `ohspotted_update_page` | Pauses or resumes the daily read, mutes the page in the daily email, or marks its signals as seen. | `page_id` | free |
| `ohspotted_unfollow_page` | Takes the page off your list. | `page_id` | free |
| `ohspotted_page_signals` | What changed on one page since you added it, newest first. `unread` keeps the ones not seen yet. | `page_id` | free |
| `ohspotted_signals` | What changed on every page of your list, newest first. | none | free |
| `ohspotted_mark_all_seen` | Marks every signal found so far as seen. | none | free |
| `ohspotted_usage` | Plan, credits left, pages followed and allowed, credits your active pages use in 30 days. | none | free |

## Signals

A signal is a change between two daily reads of a page. Each one has a kind, an importance from 1 (small news) to 3 (the kind of change you want to hear about quickly), the value before and after when there is one, and a link to see it on LinkedIn.

- **On a company page:** hiring started or stopped, team size changed, a jump in followers, a new tagline or description, a new post.
- **On a job post:** the job opened, closed or changed status.

The first read of a new page, usually within minutes, only takes the starting picture: signals are the changes found after it. A change made and undone between two reads is never seen.

## Example prompts

- "What changed on the companies I follow this week?"
- "Follow this company page and tell me when they start hiring: https://www.linkedin.com/company/…"
- "Which of the job posts I follow have closed?"
- "Show me only the important signals I haven't seen yet."
- "Mute this competitor in the daily email but keep following it."
- "How many OhSpotted credits do I have left, and how many does my list use a month?"

## Credits and errors

- The tools are free; the daily reads use credits: 3 a day for a company page (about 90 a month) and 1 for a job post. A paused page costs nothing, and resuming one needs the credits of one read. The free plan includes 120 credits a month and up to 2 pages; the Spotter plan, or credits left from a bought pack, up to 200. An account can make 600 requests an hour and add 60 pages an hour. Plans and prices: [ohspotted.com/pricing](https://www.ohspotted.com/pricing).
- Errors come back to the model as `{"error": "OhSpotted: <message>"}` with the API's own message (invalid key, no credits left, plan limit, rate limit), so it can fix the input instead of stopping.
- Calls time out after 60 seconds.

## What it does on your machine

- **Network:** calls `https://www.ohspotted.com/api/v1` only, with your `OHSPOTTED_API_KEY`, and refuses a redirect to any other address, so the key never leaves that host. Following pages uses credits on your OhSpotted account.
- **Credentials:** reads the key only through Hermes's secret scope. It stores nothing.
- **Nothing else:** no files written, no processes started, no telemetry, no self-update. Standard library only, no dependencies.

## Development

```sh
python -m pytest
```

The tests mock the network and run without Hermes installed.

## Contact

- Source: https://github.com/ohspotted/hermes-plugin-ohspotted
- OhSpotted: https://www.ohspotted.com
- Issues: https://github.com/ohspotted/hermes-plugin-ohspotted/issues
- Any company can ask for its page to be removed at [ohspotted.com/opt-out](https://www.ohspotted.com/opt-out); it is then never read again.

## License

MIT

LinkedIn® is a registered trademark of LinkedIn Corporation. OhSpotted is not affiliated with, endorsed or sponsored by LinkedIn.
