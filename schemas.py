"""Tool schemas (what the model reads) and how each tool maps to the API."""

PAGE_ID = {
    "type": "string",
    "description": "id of a followed page, from ohspotted_follow_page or ohspotted_list_pages.",
}

LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Signals returned, newest first. Default: 50.",
}

UNREAD = {
    "type": "boolean",
    "description": "true for the signals not seen yet only; false or omitted for all of them.",
}

# name: (description, JSON schema of the arguments, "METHOD /path" ("/path" alone is a GET), {argument: API parameter}, fixed parameters)
TOOLS = {
    'ohspotted_follow_page': (
        ("Follow a public LinkedIn company page or job post, so OhSpotted reads it once a day (never in real "
         "time) and records what changed as signals: hiring started or stopped, a job opened, closed or changed, "
         "team size, a jump in followers, a new tagline, description or post. The first read, usually within minutes, takes the starting "
         "picture; signals are the changes found after it. Each daily read costs 3 credits for a company page and "
         "1 for a job post (a company page uses about 90 credits a month). Company pages and job posts only: "
         "personal profile addresses are refused."),
        {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": (
                        "LinkedIn address of a company page (linkedin.com/company/...) or job post "
                        "(linkedin.com/jobs/view/...), as copied from a browser."
                    ),
                }
            },
            "required": ["url"],
        },
        'POST /targets',
        {'url': 'url'},
        {},
    ),
    'ohspotted_list_pages': (
        ("List the LinkedIn company pages and job posts you follow, newest first, with each one's state (active, "
         "paused, muted) and its latest signal. Send url to know whether one page is on the list. Free."),
        {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Only the page that follows this LinkedIn address (one item, or none)."},
                "kind": {
                    "type": "string",
                    "enum": ["company", "job"],
                    "description": "Only company pages, or only job posts.",
                },
                "page": {"type": "integer", "minimum": 1, "description": "Page number. Default: 1."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "description": "Pages per page of results. Default: 50."},
            },
            "required": [],
        },
        '/targets',
        {'url': 'url', 'kind': 'kind', 'page': 'page', 'limit': 'limit'},
        {},
    ),
    'ohspotted_page': (
        "Get one followed page: its LinkedIn address, kind, state and latest signal. Free.",
        {
            "type": "object",
            "properties": {"page_id": PAGE_ID},
            "required": ["page_id"],
        },
        '/targets/{id}',
        {'page_id': 'id'},
        {},
    ),
    'ohspotted_update_page': (
        ("Pause or resume a followed page (a paused page is not read and costs nothing; resuming needs the credits "
         "of one read), mute it (still read, its signals kept, but left out of the daily email), or mark its "
         "signals as seen. Send only what changes. Free."),
        {
            "type": "object",
            "properties": {
                "page_id": PAGE_ID,
                "paused": {"type": "boolean", "description": "true pauses the daily read; false resumes it."},
                "muted": {"type": "boolean", "description": "true leaves the page out of the daily email; false puts it back."},
                "seen": {"type": "boolean", "description": "true marks every signal found on the page so far as seen (false is refused)."},
            },
            "required": ["page_id"],
        },
        'PATCH /targets/{id}',
        {'page_id': 'id', 'paused': 'paused', 'muted': 'muted', 'seen': 'seen'},
        {},
    ),
    'ohspotted_unfollow_page': (
        ("Stop following a page: it leaves your list and its signals are no longer shown. Free. Ask the user "
         "before calling it."),
        {
            "type": "object",
            "properties": {"page_id": PAGE_ID},
            "required": ["page_id"],
        },
        'DELETE /targets/{id}',
        {'page_id': 'id'},
        {},
    ),
    'ohspotted_page_signals': (
        ("Read what changed on one followed company page or job post since you added it, newest first. A signal "
         "is a change between two daily reads, with its importance (1 to 3), the value before and after when there "
         "is one, and a link to see it on LinkedIn. Free."),
        {
            "type": "object",
            "properties": {"page_id": PAGE_ID, "limit": LIMIT, "unread": UNREAD},
            "required": ["page_id"],
        },
        '/targets/{id}/signals',
        {'page_id': 'id', 'limit': 'limit', 'unread': 'unread'},
        {},
    ),
    'ohspotted_signals': (
        ("Read what changed on every company page and job post you follow, newest first: the company and hiring "
         "signals of your whole list. Free."),
        {
            "type": "object",
            "properties": {"limit": LIMIT, "unread": UNREAD},
            "required": [],
        },
        '/signals',
        {'limit': 'limit', 'unread': 'unread'},
        {},
    ),
    'ohspotted_mark_all_seen': (
        "Mark every signal found so far as seen, on every page of your list. Free.",
        {"type": "object", "properties": {}, "required": []},
        'POST /signals/seen',
        {},
        {},
    ),
    'ohspotted_usage': (
        ("Your OhSpotted account: plan, credits left, how many pages you follow and how many the plan allows, and "
         "the credits your active pages use in 30 days. Free."),
        {"type": "object", "properties": {}, "required": []},
        '/usage',
        {},
        {},
    ),
}
