"""
The Equity Equation: Leadership When the Stakes Are Unequal
Interactive simulator for a Leadership Development cohort.

Equity in leadership is the practice of adjusting access, expectations,
information, protection, and accountability when the stakes are uneven.
"""

import streamlit as st
import sqlite3
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
from pathlib import Path
from contextlib import closing
import json

# ============== CONFIG ==============

st.set_page_config(
    page_title="The Equity Equation",
    page_icon="●",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Palette - Baltimore City Health Department brand colors
# Black + Baltimore Gold (heritage) + Light Teal Blue (public health accent)
INK = "#000000"        # BCHD Black (primary structural)
GOLD = "#FFCD00"       # Baltimore Gold (Pantone 116, heritage accent)
TEAL = "#5DAFC9"       # BCHD Light Teal Blue (public health accent)
DEEP = "#1A1A1A"       # near-black for gradients
CREAM = "#FFFFFF"      # white canvas (kept name for downstream references)
BG_SOFT = "#F8FAFB"    # very soft off-white for subtle layering
SAND = "#E5E7EB"       # subtle divider gray
STEEL = "#6B7280"      # secondary text / muted
TEXT = "#1F2937"       # body text charcoal
WHITE = "#FFFFFF"

# Impact feedback colors (for simulator results)
GREEN = "#2E7D32"      # forest green - reduced inequity
AMBER = "#B7791F"      # deeper amber - ignored inequity (distinct from brand gold)
RED = "#C8242C"        # Maryland red - amplified inequity

DB_PATH = Path("equity_equation.db")

# ============== FRAMEWORK ==============

DIMENSIONS = [
    {
        "key": "power",
        "label": "Power",
        "question": "Who has more power here?",
        "definition": "The ability to set the terms, define what counts, and decide what happens next.",
    },
    {
        "key": "risk",
        "label": "Risk",
        "question": "Who has more to lose?",
        "definition": "The exposure each person carries if this goes wrong.",
    },
    {
        "key": "access",
        "label": "Access",
        "question": "Who has less information, context, or clarity?",
        "definition": "Whether each person can reach what they need to do well.",
    },
    {
        "key": "voice",
        "label": "Voice",
        "question": "Who is expected to speak up, and who is expected to absorb?",
        "definition": "Whose words carry weight, and whose silence is allowed to be expensive.",
    },
    {
        "key": "consequence",
        "label": "Consequence",
        "question": "Who gets protected when the decision goes wrong?",
        "definition": "Whether the cost of failure is shared or shouldered by one party.",
    },
]

DIM_KEYS = [d["key"] for d in DIMENSIONS]
DIM_LABEL = {d["key"]: d["label"] for d in DIMENSIONS}

# ============== SCENARIOS ==============
# Each scenario has: id, title, story, dimensions_in_play, actions
# actions: list of {label, impact ("reduce"|"ignore"|"amplify"), score, feedback}

SCENARIOS = [
    {
        "id": "s01_missed_deadline",
        "n": "01",
        "title": "The Missed Deadline",
        "story": (
            "A new employee misses a deadline. Their manager has known for two weeks "
            "that the instructions were unclear but says nothing until the final meeting, "
            "where the missed deadline is discussed in front of the team."
        ),
        "dimensions": ["access", "voice", "consequence", "power"],
        "framing": (
            "Most people read this and see a missed deadline. The actual inequity lives "
            "earlier: in unequal access to clarity, unequal voice to ask for it, and "
            "unequal consequence when both fail."
        ),
        "actions": [
            {
                "label": "Address the missed deadline professionally and set clearer expectations going forward.",
                "impact": "amplify",
                "score": -2,
                "feedback": (
                    "This frames the situation as an employee performance issue. The manager who "
                    "withheld clarity for two weeks faces no accountability. The new employee absorbs "
                    "the full cost of an asymmetry the manager created. Inequity widens."
                ),
            },
            {
                "label": "Take the new employee aside, coach them on asking questions sooner, and give them a recovery plan.",
                "impact": "ignore",
                "score": 0,
                "feedback": (
                    "Well intentioned, but it puts the burden of fixing the asymmetry on the same "
                    "person who couldn't surface it in the first place. The manager who held the "
                    "clarity is left untouched. The lesson the new employee learns is that they "
                    "must work harder to extract information that should have been offered."
                ),
            },
            {
                "label": "Name openly that instructions were unclear for two weeks, restart the project clock, and have a separate conversation with the manager.",
                "impact": "reduce",
                "score": 2,
                "feedback": (
                    "This is the move. Naming what happened restores access. Restarting the clock "
                    "redistributes consequence. The conversation with the manager places "
                    "accountability where it actually belongs. The new employee survives the meeting "
                    "with their standing intact."
                ),
            },
            {
                "label": "Set up a recurring check-in process for all new employees so this doesn't happen again.",
                "impact": "ignore",
                "score": 0,
                "feedback": (
                    "Good systemic instinct, weak in-the-moment move. The new employee still bears "
                    "the cost of this incident. Build the system, but not as a substitute for "
                    "addressing the asymmetry already in front of you."
                ),
            },
        ],
    },
    {
        "id": "s02_open_door",
        "n": "02",
        "title": "The Open Door",
        "story": (
            "A senior leader tells the team \"my door is always open.\" In practice, only the "
            "most visible, confident team members ever walk through it. The quieter members never "
            "come, and their work goes unseen at the top of the org."
        ),
        "dimensions": ["access", "voice", "power"],
        "framing": (
            "An open door is not the same as equal access. When access requires self-advocacy, "
            "the people most able to self-advocate get more of it. The asymmetry compounds in "
            "visibility, opportunity, and eventually promotion."
        ),
        "actions": [
            {
                "label": "Trust that people will come if they need to. The door really is open.",
                "impact": "amplify",
                "score": -2,
                "feedback": (
                    "The illusion of equal access. The same confident voices keep getting heard. "
                    "Quieter team members keep being invisible to leadership. Six months from now, "
                    "the gap between who is seen and who is not will be wider than it is today."
                ),
            },
            {
                "label": "Send a survey asking what's getting in the way of people coming to you.",
                "impact": "ignore",
                "score": 0,
                "feedback": (
                    "Adds another layer that requires self-advocacy. The people who don't come "
                    "through the door usually don't fill out the survey honestly either, for the "
                    "same reasons. You'll get answers from the same voices you already hear."
                ),
            },
            {
                "label": "Schedule rotating monthly 1:1s with every team member directly.",
                "impact": "reduce",
                "score": 2,
                "feedback": (
                    "This redistributes access. It removes the requirement to self-advocate to be "
                    "seen. It also surfaces work and ideas you would have missed. The pattern "
                    "shifts because you changed the structure of the exchange, not because people "
                    "got more confident."
                ),
            },
            {
                "label": "Ask the most visible team members to share airtime in meetings.",
                "impact": "ignore",
                "score": 0,
                "feedback": (
                    "Helpful for voice in meetings, but does not address the access asymmetry. "
                    "The quieter team members are still invisible to you outside the room. A "
                    "partial move that often substitutes for the harder structural change."
                ),
            },
        ],
    },
    {
        "id": "s03_feedback",
        "n": "03",
        "title": "The Feedback That Felt Like a Threat",
        "story": (
            "A leader gives \"direct feedback\" to a junior staff member during a team meeting. "
            "The leader walks away thinking it was useful coaching. The staff member spends the "
            "night updating their resume."
        ),
        "dimensions": ["power", "risk", "consequence", "voice"],
        "framing": (
            "A person with authority can call something feedback. The person receiving it across "
            "a power line experiences it as career risk. The same words, said in the same tone, "
            "land in two different rooms because the stakes are not the same."
        ),
        "actions": [
            {
                "label": "Trust the leader knew what they were doing. Feedback delivered, lesson learned.",
                "impact": "amplify",
                "score": -2,
                "feedback": (
                    "The leader's read of the moment is shaped by their own asymmetric position. "
                    "The cost was paid entirely by the staff member, who has no equivalent way to "
                    "give feedback back. Repeating this pattern is how junior people quietly leave."
                ),
            },
            {
                "label": "Privately follow up with the staff member to see how it landed.",
                "impact": "ignore",
                "score": 0,
                "feedback": (
                    "Caring for the person is good. It does not change the system that produced "
                    "the moment. The leader will deliver the same kind of public feedback again "
                    "next week, and you will be cleaning up after it again."
                ),
            },
            {
                "label": "Coach the leader on the difference between feedback they intend and feedback as it lands across power lines.",
                "impact": "reduce",
                "score": 2,
                "feedback": (
                    "This addresses the asymmetry where it actually lives, in the leader's "
                    "awareness. It changes how future feedback gets delivered. It treats the "
                    "leader as someone capable of growth rather than someone to be worked around."
                ),
            },
            {
                "label": "Establish a norm that critical feedback happens 1:1, not in team settings.",
                "impact": "reduce",
                "score": 2,
                "feedback": (
                    "A structural move that redistributes consequence permanently. The asymmetry "
                    "between giver and receiver does not disappear, but the public stakes are "
                    "removed. Combined with the previous option, this is the strongest play."
                ),
            },
        ],
    },
    {
        "id": "s04_assumed_burden",
        "n": "04",
        "title": "The Assumed Burden",
        "story": (
            "The team is short-staffed. In a meeting, the senior person asks \"who can take this on?\" "
            "After a long silence, the most junior person volunteers. Nobody mentions that this is "
            "the third time in two months this has happened."
        ),
        "dimensions": ["power", "voice", "consequence"],
        "framing": (
            "\"Who can take this on?\" sounds like an open question. Across a power line, in a "
            "silent room, it is a question only some people can decline. The junior person did "
            "not volunteer in any meaningful sense. The silence assigned them the work."
        ),
        "actions": [
            {
                "label": "Thank the junior person and move on with the meeting.",
                "impact": "amplify",
                "score": -2,
                "feedback": (
                    "The pattern is now confirmed. The junior person learned again that "
                    "volunteering is what gets recognized, and that declining is not a real "
                    "option. The rest of the team learned that the silence works in their favor."
                ),
            },
            {
                "label": "Privately ask the junior person if they actually have capacity for it.",
                "impact": "ignore",
                "score": 0,
                "feedback": (
                    "This puts the burden of declining on the same person who could not decline "
                    "in the room. They will say yes again. The asymmetry is preserved with a "
                    "veneer of care."
                ),
            },
            {
                "label": "Pause the meeting and reassign by capacity, not by who spoke first.",
                "impact": "reduce",
                "score": 2,
                "feedback": (
                    "This redistributes the burden using a fairer mechanism than \"who can take "
                    "this on.\" It also tells the junior person that the room has noticed the "
                    "pattern, even if no one names it explicitly."
                ),
            },
            {
                "label": "Name the pattern openly: this is the third time the junior person has volunteered.",
                "impact": "reduce",
                "score": 2,
                "feedback": (
                    "Naming it is the harder move and the more durable one. It breaks the silence "
                    "that produced the assignment. It also makes it socially possible for the "
                    "junior person to decline next time without it costing them."
                ),
            },
        ],
    },
]

NUM_SCENARIOS = len(SCENARIOS)
SCENARIO_BY_ID = {s["id"]: s for s in SCENARIOS}

# ============== DATABASE ==============

def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alias TEXT,
                scenario_id TEXT,
                dimensions_seen TEXT,
                action_label TEXT,
                impact TEXT,
                score INTEGER,
                created_at TEXT,
                UNIQUE(alias, scenario_id)
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS commitments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alias TEXT UNIQUE,
                asymmetry TEXT,
                move TEXT,
                commitment TEXT,
                created_at TEXT
            )
        """)
        conn.commit()


def save_response(alias, scenario_id, dimensions_seen, action_label, impact, score):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM responses WHERE alias = ? AND scenario_id = ?",
                  (alias, scenario_id))
        c.execute("""
            INSERT INTO responses (alias, scenario_id, dimensions_seen, action_label,
                                   impact, score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (alias, scenario_id, json.dumps(dimensions_seen), action_label,
              impact, score, datetime.now().isoformat()))
        conn.commit()


def get_user_responses(alias):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        rows = pd.read_sql(
            "SELECT * FROM responses WHERE alias = ?",
            conn, params=(alias,)
        )
    return rows


def save_commitment(alias, asymmetry, move, commitment):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM commitments WHERE alias = ?", (alias,))
        c.execute("""
            INSERT INTO commitments (alias, asymmetry, move, commitment, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (alias, asymmetry, move, commitment, datetime.now().isoformat()))
        conn.commit()


def get_all_responses():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        return pd.read_sql("SELECT * FROM responses", conn)


def get_all_commitments():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        return pd.read_sql("SELECT * FROM commitments", conn)


def reset_session_data():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM responses")
        c.execute("DELETE FROM commitments")
        conn.commit()


# ============== STYLING ==============

def inject_css():
    st.markdown(f"""
    <style>
        .stApp {{ background-color: {CREAM}; }}

        /* Sidebar - BCHD black with teal/gold accents */
        section[data-testid="stSidebar"] {{ background-color: {INK}; }}
        section[data-testid="stSidebar"] * {{ color: {WHITE} !important; }}
        section[data-testid="stSidebar"] .stRadio label,
        section[data-testid="stSidebar"] .stTextInput label,
        section[data-testid="stSidebar"] .stCheckbox label {{
            color: {TEAL} !important;
            font-size: 0.85rem;
            letter-spacing: 0.05em;
        }}

        /* Headers - clean sans-serif, BCHD-style */
        h1, h2, h3 {{
            color: {INK};
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            font-weight: 700;
            letter-spacing: -0.01em;
        }}
        h1 {{ font-weight: 800; }}

        /* Eyebrow - teal, the BCHD public health accent */
        .ae-eyebrow {{
            color: {TEAL};
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.2em;
            text-transform: uppercase;
            margin-bottom: 0.5rem;
        }}

        /* Cards - clean white with teal left border (primary) */
        .ae-card {{
            background: {WHITE};
            border-left: 4px solid {TEAL};
            padding: 1.5rem 1.75rem;
            margin: 1rem 0;
            border-radius: 2px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
        }}
        .ae-card-quiet {{
            background: {WHITE};
            padding: 1.25rem 1.5rem;
            margin: 0.75rem 0;
            border: 1px solid {SAND};
            border-radius: 2px;
        }}

        /* Editorial quote - serif for gravitas, gold accent border */
        .ae-quote {{
            font-family: Georgia, "Times New Roman", serif;
            font-style: italic;
            font-size: 1.4rem;
            color: {INK};
            line-height: 1.5;
            padding: 0.75rem 0 0.75rem 1.25rem;
            border-left: 4px solid {GOLD};
            margin: 1rem 0;
        }}

        /* Divider - gold (Baltimore heritage accent) */
        .ae-divider {{
            height: 3px;
            width: 60px;
            background: {GOLD};
            margin: 1rem 0;
        }}

        .ae-meta {{
            color: {STEEL};
            font-size: 0.9rem;
            font-style: italic;
        }}

        /* Story callout - the scenario text */
        .ae-story {{
            background: {BG_SOFT};
            padding: 1.5rem 1.75rem;
            border-left: 4px solid {INK};
            font-size: 1.1rem;
            line-height: 1.65;
            color: {INK};
            margin: 1rem 0;
        }}

        /* Impact feedback blocks */
        .ae-feedback-reduce {{
            background: rgba(46, 125, 50, 0.06);
            border-left: 4px solid {GREEN};
            padding: 1.25rem 1.5rem;
            margin: 1rem 0;
        }}
        .ae-feedback-ignore {{
            background: rgba(183, 121, 31, 0.06);
            border-left: 4px solid {AMBER};
            padding: 1.25rem 1.5rem;
            margin: 1rem 0;
        }}
        .ae-feedback-amplify {{
            background: rgba(200, 36, 44, 0.06);
            border-left: 4px solid {RED};
            padding: 1.25rem 1.5rem;
            margin: 1rem 0;
        }}

        /* Impact tags */
        .ae-impact-tag {{
            display: inline-block;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.15em;
            text-transform: uppercase;
            padding: 0.25rem 0.75rem;
            border-radius: 2px;
            margin-bottom: 0.5rem;
        }}
        .tag-reduce {{ background: {GREEN}; color: {WHITE}; }}
        .tag-ignore {{ background: {AMBER}; color: {WHITE}; }}
        .tag-amplify {{ background: {RED}; color: {WHITE}; }}

        .ae-progress {{
            font-size: 0.85rem;
            color: {STEEL};
            letter-spacing: 0.15em;
            text-transform: uppercase;
            margin-bottom: 1rem;
        }}

        /* Commitment card - BCHD black with teal label and gold accent */
        .ae-commitment-card {{
            background: {INK};
            color: {WHITE};
            padding: 2.5rem 2rem;
            border-radius: 4px;
            margin: 1.5rem 0;
            border-top: 4px solid {GOLD};
        }}
        .ae-commitment-card .label {{
            color: {TEAL};
            font-size: 0.7rem;
            letter-spacing: 0.25em;
            text-transform: uppercase;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }}
        .ae-commitment-card .quote {{
            font-family: Georgia, "Times New Roman", serif;
            font-size: 1.4rem;
            font-style: italic;
            line-height: 1.5;
            color: {WHITE};
            margin: 0.75rem 0;
        }}
        .ae-commitment-card .move {{
            color: {GOLD};
            font-family: Georgia, "Times New Roman", serif;
            font-style: italic;
            font-size: 1.1rem;
        }}

        /* Buttons - black with gold hover (Baltimore connection) */
        .stButton>button {{
            background: {INK};
            color: {WHITE};
            border: none;
            border-radius: 2px;
            padding: 0.5rem 1.5rem;
            font-weight: 600;
            letter-spacing: 0.05em;
        }}
        .stButton>button:hover {{
            background: {DEEP};
            color: {GOLD};
            border: none;
        }}

        /* Closing card - the final landing moment */
        .ae-closing {{
            background: {INK};
            color: {WHITE};
            padding: 3rem 2.5rem;
            border-radius: 4px;
            margin: 1.5rem 0;
            border-top: 4px solid {GOLD};
        }}
        .ae-closing .closing-quote {{
            font-family: Georgia, "Times New Roman", serif;
            font-size: 1.65rem;
            line-height: 1.5;
            color: {WHITE};
        }}
        .ae-closing .closing-accent {{
            color: {TEAL};
            font-style: italic;
        }}
    </style>
    """, unsafe_allow_html=True)


# ============== HELPERS ==============

def require_alias():
    """Returns alias if set, else shows warning and returns None."""
    if not st.session_state.get("alias"):
        st.warning("Add your alias on the Welcome page first.")
        return None
    return st.session_state["alias"]


def progress_string(current_idx):
    return f"Scenario {current_idx + 1} of {NUM_SCENARIOS}"


def impact_class(impact):
    return {"reduce": "ae-feedback-reduce",
            "ignore": "ae-feedback-ignore",
            "amplify": "ae-feedback-amplify"}[impact]


def impact_tag(impact):
    label = {"reduce": "REDUCED INEQUITY",
             "ignore": "IGNORED INEQUITY",
             "amplify": "AMPLIFIED INEQUITY"}[impact]
    cls = {"reduce": "tag-reduce", "ignore": "tag-ignore", "amplify": "tag-amplify"}[impact]
    return f'<span class="ae-impact-tag {cls}">{label}</span>'


# ============== PAGES ==============

def page_welcome():
    st.markdown('<div class="ae-eyebrow">Leadership Development Cohort</div>', unsafe_allow_html=True)
    st.markdown("# The Equity Equation")
    st.markdown('<div class="ae-divider"></div>', unsafe_allow_html=True)
    st.markdown("### Leadership when the stakes are unequal.")
    st.write("")

    st.markdown("""
    <div class="ae-quote">
        Most leadership training teaches us how to make decisions.
        Very few teach us how to notice who carries the cost of those decisions.
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="ae-card">', unsafe_allow_html=True)
    st.markdown("**Working definition**")
    st.markdown("""
    Equity in leadership is the practice of adjusting access, expectations, information,
    protection, and accountability when the stakes are uneven. It is not a slogan. It is
    a daily judgment call about who carries what.
    """)
    st.markdown('</div>', unsafe_allow_html=True)

    st.write("")
    st.markdown("""
    **What you'll do here**

    You'll work through four scenarios drawn from real leadership moments. For each one
    you'll first identify where the inequity actually lives, then choose what you would
    do as the leader in the room. The simulator will tell you whether your choice
    reduced, ignored, or amplified the inequity, and why.

    At the end you'll see your Equity Equation, write a one-sentence commitment, and
    take it with you.
    """)

    st.write("")
    st.markdown('<div class="ae-eyebrow">Get started</div>', unsafe_allow_html=True)
    alias = st.text_input(
        "Choose an alias for this session",
        value=st.session_state.get("alias", ""),
        placeholder="Your name, your initials, or anything you want to be tagged with",
        max_chars=30,
    )
    if alias:
        st.session_state["alias"] = alias.strip()
        st.success(f"You're set, {alias}. Move to **The Framework** in the sidebar when ready.")


def page_framework():
    st.markdown('<div class="ae-eyebrow">The Framework</div>', unsafe_allow_html=True)
    st.markdown("# Five questions, five dimensions.")
    st.markdown('<div class="ae-divider"></div>', unsafe_allow_html=True)

    st.markdown("""
    Equity is not about treating everyone differently for the sake of being different.
    It is about asking five questions before you act, and then acting on what you find.
    """)
    st.write("")

    cols = st.columns(2)
    for i, d in enumerate(DIMENSIONS):
        col = cols[i % 2]
        with col:
            st.markdown(f"""
            <div class="ae-card-quiet">
                <div style="color: {TEAL}; font-size: 0.75rem; font-weight: 700;
                            letter-spacing: 0.2em; text-transform: uppercase;
                            margin-bottom: 0.4rem;">
                    {d['label']}
                </div>
                <div style="font-family: Georgia, 'Times New Roman', serif; font-style: italic; font-size: 1.1rem;
                            color: {INK}; margin-bottom: 0.5rem; line-height: 1.4;">
                    "{d['question']}"
                </div>
                <div style="color: {STEEL}; font-size: 0.95rem;">
                    {d['definition']}
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.write("")
    st.markdown("""
    <div class="ae-card">
        <strong>The leadership shift</strong><br><br>
        A supervisor and a staff member sit in the same meeting and do not carry the same risk.
        A new employee and a senior leader hear the same instruction and do not have the same
        context. A person with authority can call something "feedback" while the person
        receiving it experiences career risk. Equity in leadership starts with naming those gaps.
    </div>
    """, unsafe_allow_html=True)

    st.write("")
    st.info("When the facilitator gives the cue, move to **Scenario 01** in the sidebar.")


def render_scenario(scenario, idx):
    """Render a single scenario page."""
    alias = require_alias()
    if not alias:
        return

    sid = scenario["id"]
    st.markdown(f'<div class="ae-eyebrow">Scenario {scenario["n"]} / The Equity Equation Simulator</div>',
                unsafe_allow_html=True)
    st.markdown(f"# {scenario['title']}")
    st.markdown(f'<div class="ae-progress">{progress_string(idx)}</div>', unsafe_allow_html=True)

    # The story
    st.markdown(f'<div class="ae-story">{scenario["story"]}</div>', unsafe_allow_html=True)
    st.write("")

    # Step 1: Where is the inequity?
    st.markdown("### Step 1. Where is the inequity?")
    st.markdown(
        '<div class="ae-meta">Select all dimensions you see at play. There is no single right answer, but some are more in play than others.</div>',
        unsafe_allow_html=True
    )

    state_key_dims = f"dims_{sid}"
    state_key_action = f"action_{sid}"
    state_key_submitted = f"submitted_{sid}"

    dims_selected = st.session_state.get(state_key_dims, [])
    cols = st.columns(5)
    new_dims = []
    for i, d in enumerate(DIMENSIONS):
        with cols[i]:
            checked = st.checkbox(
                d["label"],
                value=d["key"] in dims_selected,
                key=f"chk_{sid}_{d['key']}",
            )
            if checked:
                new_dims.append(d["key"])
    st.session_state[state_key_dims] = new_dims

    st.write("")

    # Step 2: What would you do?
    st.markdown("### Step 2. What would you do as the leader?")
    action_labels = [a["label"] for a in scenario["actions"]]
    chosen_action = st.radio(
        "Choose one:",
        options=action_labels,
        key=f"radio_{sid}",
        index=None,
        label_visibility="collapsed",
    )

    st.write("")
    submit_disabled = chosen_action is None
    if st.button("Submit my response", key=f"submit_{sid}", disabled=submit_disabled, type="primary"):
        chosen_obj = next(a for a in scenario["actions"] if a["label"] == chosen_action)
        save_response(
            alias=alias,
            scenario_id=sid,
            dimensions_seen=new_dims,
            action_label=chosen_action,
            impact=chosen_obj["impact"],
            score=chosen_obj["score"],
        )
        st.session_state[state_key_submitted] = True
        st.rerun()

    # Step 3: Feedback (only after submission)
    if st.session_state.get(state_key_submitted):
        responses = get_user_responses(alias)
        my_row = responses[responses["scenario_id"] == sid]
        if not my_row.empty:
            row = my_row.iloc[0]
            chosen_label = row["action_label"]
            chosen_obj = next(a for a in scenario["actions"] if a["label"] == chosen_label)

            st.write("")
            st.markdown("### Step 3. The impact of your choice")

            cls = impact_class(chosen_obj["impact"])
            tag = impact_tag(chosen_obj["impact"])
            st.markdown(f"""
            <div class="{cls}">
                {tag}
                <div style="font-family: Georgia, 'Times New Roman', serif; font-style: italic; font-size: 1.1rem;
                            color: {INK}; margin: 0.5rem 0; line-height: 1.5;">
                    "{chosen_label}"
                </div>
                <div style="color: {INK}; margin-top: 0.75rem; line-height: 1.55;">
                    {chosen_obj['feedback']}
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Where the inequity actually lives
            actual_dims = scenario["dimensions"]
            user_dims = json.loads(row["dimensions_seen"])
            hits = [d for d in user_dims if d in actual_dims]
            misses = [d for d in actual_dims if d not in user_dims]
            extras = [d for d in user_dims if d not in actual_dims]

            st.write("")
            st.markdown("**Where the inequity actually lives in this scenario**")
            actual_labels = ", ".join(DIM_LABEL[k] for k in actual_dims)
            st.markdown(f'<div class="ae-meta">{actual_labels}</div>', unsafe_allow_html=True)

            if hits:
                st.markdown(f"You named: **{', '.join(DIM_LABEL[k] for k in hits)}**.")
            if misses:
                st.markdown(f"You missed: *{', '.join(DIM_LABEL[k] for k in misses)}*.")

            st.write("")
            st.markdown(f"""
            <div class="ae-card">
                <strong>The framing</strong><br><br>
                {scenario['framing']}
            </div>
            """, unsafe_allow_html=True)

            st.write("")
            next_idx = idx + 1
            if next_idx < NUM_SCENARIOS:
                next_label = SCENARIOS[next_idx]["title"]
                st.info(f"When the facilitator gives the cue, continue to **Scenario {SCENARIOS[next_idx]['n']}: {next_label}** in the sidebar.")
            else:
                st.info("All scenarios complete. Move to **Your Equity Equation** in the sidebar.")


def page_score():
    alias = require_alias()
    if not alias:
        return

    st.markdown('<div class="ae-eyebrow">Your Results</div>', unsafe_allow_html=True)
    st.markdown("# Your Equity Equation.")
    st.markdown('<div class="ae-divider"></div>', unsafe_allow_html=True)

    responses = get_user_responses(alias)
    if responses.empty:
        st.warning("Complete the scenarios first to see your equity equation.")
        return

    if len(responses) < NUM_SCENARIOS:
        st.warning(f"You've completed {len(responses)} of {NUM_SCENARIOS} scenarios. Finish the rest for the full picture.")

    # Counts
    counts = responses["impact"].value_counts().to_dict()
    n_reduce = counts.get("reduce", 0)
    n_ignore = counts.get("ignore", 0)
    n_amplify = counts.get("amplify", 0)
    total_score = int(responses["score"].sum())

    # Score categorization
    if total_score >= 4:
        category = "Equity Reducer"
        category_meta = "Your decisions consistently moved toward redistributing access, voice, and consequence."
    elif total_score > 0:
        category = "Equity Aware"
        category_meta = "You see the asymmetries clearly. Your moves reduce inequity more often than they amplify it."
    elif total_score == 0:
        category = "Equity Witness"
        category_meta = "You recognize the asymmetries but tend to stop short of intervening. Awareness without action leaves the math unchanged."
    elif total_score >= -4:
        category = "Equity Drift"
        category_meta = "Some of your choices preserved or amplified the asymmetries. Worth examining the patterns."
    else:
        category = "Equity Amplifier"
        category_meta = "Across the scenarios, your choices tended to widen the gap. The good news: this is a learnable skill, and you've now seen how the math runs."

    # Top-line counts
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown('<div class="ae-card-quiet">', unsafe_allow_html=True)
        st.markdown(f"<div class='ae-eyebrow'>Reduced</div><div style='font-size:2.5rem;font-family:Georgia;color:{GREEN};font-weight:700;'>{n_reduce}</div>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="ae-card-quiet">', unsafe_allow_html=True)
        st.markdown(f"<div class='ae-eyebrow'>Ignored</div><div style='font-size:2.5rem;font-family:Georgia;color:{AMBER};font-weight:700;'>{n_ignore}</div>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="ae-card-quiet">', unsafe_allow_html=True)
        st.markdown(f"<div class='ae-eyebrow'>Amplified</div><div style='font-size:2.5rem;font-family:Georgia;color:{RED};font-weight:700;'>{n_amplify}</div>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c4:
        st.markdown('<div class="ae-card-quiet">', unsafe_allow_html=True)
        st.markdown(f"<div class='ae-eyebrow'>Net Score</div><div style='font-size:2.5rem;font-family:Georgia;color:{INK};font-weight:700;'>{'+' if total_score>0 else ''}{total_score}</div>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.write("")
    st.markdown(f"""
    <div class="ae-card">
        <div class="ae-eyebrow">Your profile</div>
        <div style="font-family: Georgia, serif; font-size: 1.5rem; color: {INK}; font-weight: 700;
                    margin-bottom: 0.5rem;">
            {category}
        </div>
        <div style="color: {STEEL}; line-height: 1.55;">
            {category_meta}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Per-scenario breakdown
    st.write("")
    st.markdown("### Your scenario by scenario")
    for _, row in responses.iterrows():
        sc = SCENARIO_BY_ID[row["scenario_id"]]
        cls = impact_class(row["impact"])
        tag = impact_tag(row["impact"])
        st.markdown(f"""
        <div class="{cls}">
            {tag}
            <div style="font-weight: 700; color: {INK}; margin-top: 0.25rem; font-size: 1.05rem;">
                Scenario {sc['n']}: {sc['title']}
            </div>
            <div style="color: {STEEL}; font-style: italic; margin-top: 0.5rem; font-size: 0.95rem;">
                You chose: "{row['action_label']}"
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Perception score
    st.write("")
    st.markdown("### How well you read the dimensions")
    perception_data = []
    for _, row in responses.iterrows():
        sc = SCENARIO_BY_ID[row["scenario_id"]]
        actual = set(sc["dimensions"])
        seen = set(json.loads(row["dimensions_seen"]))
        hits = len(actual & seen)
        total = len(actual)
        perception_data.append({
            "Scenario": f"{sc['n']}. {sc['title']}",
            "Identified": hits,
            "In play": total,
        })
    perception_df = pd.DataFrame(perception_data)
    st.dataframe(perception_df, use_container_width=True, hide_index=True)

    st.write("")
    st.info("When you're ready, head to **Make Your Move** in the sidebar.")


def page_commitment():
    alias = require_alias()
    if not alias:
        return

    st.markdown('<div class="ae-eyebrow">Make Your Move</div>', unsafe_allow_html=True)
    st.markdown("# One asymmetry. One move. One sentence.")
    st.markdown('<div class="ae-divider"></div>', unsafe_allow_html=True)

    st.markdown("""
    Pick a real asymmetry currently active in your work life. Choose the move you'll make.
    Write the commitment. Public commitment compounds. Private commitment dissolves.
    """)
    st.write("")

    asymmetry = st.text_input(
        "Name the asymmetry you will address",
        placeholder="e.g., My most junior teammate carries every meeting note",
        max_chars=200,
    )

    move_options = [
        "Adjust access — change who has the information, time, or context they need",
        "Adjust voice — change who gets heard, and how",
        "Adjust protection — change who gets shielded when the decision goes wrong",
        "Adjust accountability — change who is held responsible when stakes are uneven",
        "Name the asymmetry openly so the room can act on it",
    ]
    move = st.radio("Which kind of move are you making?", options=move_options, index=None)

    commitment = st.text_area(
        "Write your one-sentence commitment",
        placeholder="Specific. Time-bound. Something a peer could check on in two weeks.",
        max_chars=300,
        height=100,
    )

    if asymmetry and move and commitment:
        if st.button("Lock in my commitment", type="primary"):
            save_commitment(alias, asymmetry, move, commitment)
            st.session_state["committed"] = True
            st.rerun()

    if st.session_state.get("committed"):
        st.markdown(f"""
        <div class="ae-commitment-card">
            <div class="label">Commitment / {alias}</div>
            <div class="quote">"{commitment}"</div>
            <div class="move">{move}</div>
            <div style="margin-top: 1rem; color: #B8BCC4; font-size: 0.9rem;">
                Asymmetry addressed: <em>{asymmetry}</em>
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown(
            '<div class="ae-meta">Screenshot this card. Share it with one person in the cohort '
            'before you leave the room.</div>',
            unsafe_allow_html=True
        )
        st.write("")
        st.info("Move to **Close** in the sidebar when the facilitator wraps the session.")


def page_close():
    st.markdown('<div class="ae-eyebrow">Close</div>', unsafe_allow_html=True)
    st.markdown("# The Equity Equation.")
    st.markdown('<div class="ae-divider"></div>', unsafe_allow_html=True)

    st.markdown(f"""
    <div class="ae-closing">
        <div class="closing-quote">
            Leadership equity begins when we stop asking whether people are in the same room
            and start asking whether they have <span class="closing-accent">the same ability
            to survive what happens in that room.</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.write("")
    st.markdown("""
    Take the equation with you. Equity is not a slogan. It is a question you ask in every meeting,
    every decision, every room you walk into. Power, risk, access, voice, consequence.
    Five questions. Asked again and again until they become the way you lead.
    """)


def page_cohort():
    """Facilitator-only aggregated view."""
    st.markdown('<div class="ae-eyebrow">Facilitator View</div>', unsafe_allow_html=True)
    st.markdown("# The cohort, in aggregate.")
    st.markdown('<div class="ae-divider"></div>', unsafe_allow_html=True)

    responses = get_all_responses()
    commitments = get_all_commitments()

    # Top-line metrics
    n_participants = responses["alias"].nunique() if not responses.empty else 0
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="ae-card-quiet">', unsafe_allow_html=True)
        st.metric("Participants", n_participants)
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="ae-card-quiet">', unsafe_allow_html=True)
        st.metric("Responses", len(responses))
        st.markdown('</div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="ae-card-quiet">', unsafe_allow_html=True)
        st.metric("Commitments", len(commitments))
        st.markdown('</div>', unsafe_allow_html=True)

    if responses.empty:
        st.info("Waiting on the first response.")
        return

    st.write("")
    st.markdown("### Per-scenario impact distribution")
    st.markdown('<div class="ae-meta">For each scenario, how the cohort split across reducing, ignoring, and amplifying inequity.</div>', unsafe_allow_html=True)

    for sc in SCENARIOS:
        sc_responses = responses[responses["scenario_id"] == sc["id"]]
        if sc_responses.empty:
            continue
        impact_counts = sc_responses["impact"].value_counts().to_dict()
        n_red = impact_counts.get("reduce", 0)
        n_ign = impact_counts.get("ignore", 0)
        n_amp = impact_counts.get("amplify", 0)
        total = n_red + n_ign + n_amp

        fig = go.Figure()
        fig.add_trace(go.Bar(
            y=["Cohort"], x=[n_red], orientation="h", name="Reduced",
            marker=dict(color=GREEN), text=f"{n_red}", textposition="inside",
            textfont=dict(color=CREAM)
        ))
        fig.add_trace(go.Bar(
            y=["Cohort"], x=[n_ign], orientation="h", name="Ignored",
            marker=dict(color=AMBER), text=f"{n_ign}", textposition="inside",
            textfont=dict(color=CREAM)
        ))
        fig.add_trace(go.Bar(
            y=["Cohort"], x=[n_amp], orientation="h", name="Amplified",
            marker=dict(color=RED), text=f"{n_amp}", textposition="inside",
            textfont=dict(color=CREAM)
        ))
        fig.update_layout(
            barmode="stack",
            paper_bgcolor=CREAM,
            plot_bgcolor=CREAM,
            height=130,
            margin=dict(l=20, r=20, t=20, b=40),
            xaxis=dict(showgrid=False, showticklabels=False),
            yaxis=dict(showticklabels=False),
            legend=dict(orientation="h", yanchor="bottom", y=-0.3, font=dict(color=INK, size=10)),
        )
        st.markdown(f"**Scenario {sc['n']}: {sc['title']}** ({total} responses)")
        st.plotly_chart(fig, use_container_width=True)

    st.write("")
    st.markdown("### Commitments in the room")
    if commitments.empty:
        st.info("Waiting on the first commitment.")
    else:
        for _, row in commitments.iterrows():
            st.markdown(f"""
            <div class="ae-card-quiet">
                <div class="ae-meta">{row['alias']}</div>
                <div style="font-family: Georgia, 'Times New Roman', serif; font-style: italic; font-size: 1.05rem;
                            color: {INK}; margin-top: 0.5rem; line-height: 1.5;">
                    "{row['commitment']}"
                </div>
                <div style="color: {STEEL}; font-size: 0.85rem; margin-top: 0.5rem;">
                    Asymmetry: {row['asymmetry']}
                </div>
            </div>
            """, unsafe_allow_html=True)


# ============== MAIN ==============

def main():
    init_db()
    inject_css()

    # Sidebar
    st.sidebar.markdown("### The Equity Equation")
    st.sidebar.markdown(
        f'<div style="color: {TEAL}; font-style: italic; font-family: Georgia, \'Times New Roman\', serif; '
        f'margin-bottom: 0.4rem; font-size: 0.9rem;">Leadership when the stakes are unequal.</div>',
        unsafe_allow_html=True
    )
    # Small gold divider - Baltimore heritage accent
    st.sidebar.markdown(
        f'<div style="height: 2px; width: 40px; background: {GOLD}; margin: 0 0 1.25rem 0;"></div>',
        unsafe_allow_html=True
    )

    if "alias" in st.session_state:
        st.sidebar.markdown(f"**Signed in as:** {st.session_state['alias']}")
        st.sidebar.write("")

    pages = ["Welcome", "The Framework"] + \
            [f"Scenario {s['n']}: {s['title']}" for s in SCENARIOS] + \
            ["Your Equity Equation", "Make Your Move", "Close"]

    page = st.sidebar.radio("Navigate", options=pages, index=0)

    st.sidebar.write("")
    st.sidebar.markdown("---")
    facilitator = st.sidebar.checkbox("Facilitator mode", value=False)
    if facilitator:
        st.sidebar.markdown(
            f'<div style="color: {TEAL}; font-size: 0.8rem;">Cohort view active.</div>',
            unsafe_allow_html=True
        )
        if st.sidebar.button("Reset all session data"):
            reset_session_data()
            st.sidebar.success("Cleared. Refresh the page.")

    # Route
    if facilitator:
        page_cohort()
    elif page == "Welcome":
        page_welcome()
    elif page == "The Framework":
        page_framework()
    elif page == "Your Equity Equation":
        page_score()
    elif page == "Make Your Move":
        page_commitment()
    elif page == "Close":
        page_close()
    else:
        # Scenario page
        for idx, sc in enumerate(SCENARIOS):
            if page == f"Scenario {sc['n']}: {sc['title']}":
                render_scenario(sc, idx)
                break


if __name__ == "__main__":
    main()
