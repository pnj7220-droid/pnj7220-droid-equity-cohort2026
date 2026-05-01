# The Equity Equation: Leadership When the Stakes Are Unequal

An interactive Streamlit simulator for a Leadership Development cohort. Participants work through four leadership scenarios, identify where the inequity actually lives, choose what they would do as the leader in the room, and see whether their decision reduced, ignored, or amplified the inequity.

This is built as a leadership development experience, not a DEI training. Equity here means leadership judgment: the practice of adjusting access, expectations, information, protection, and accountability when the stakes are uneven.

The app uses Baltimore City Health Department brand colors throughout: BCHD black for structure, Baltimore gold (`#FFCD00`) for heritage moments, and BCHD light teal blue (`#5DAFC9`) as the public health accent.

---

## What participants experience

**Welcome.** The opening hook lands first: *"Most leadership training teaches us how to make decisions. Very few teach us how to notice who carries the cost of those decisions."* Each participant chooses a session alias.

**The Framework.** Five questions, five dimensions: Power, Risk, Access, Voice, Consequence. Each is paired with the leadership question behind it (*Who has more power here? Who has more to lose? Who has less information? Who is expected to absorb the burden? Who gets protected when the decision goes wrong?*).

**Four scenarios, in sequence.**

1. **The Missed Deadline.** A new employee misses a deadline. Their manager has known for two weeks that the instructions were unclear but said nothing until the final meeting. Most participants name the missed deadline as the inequity. The simulator reveals the actual inequity lives upstream: in unequal access to clarity, voice to ask for it, and consequence when both fail.
2. **The Open Door.** A senior leader claims an open-door policy that only the most visible and confident team members ever use.
3. **The Feedback That Felt Like a Threat.** A leader gives "direct feedback" in a team meeting. The leader walks away thinking it was helpful coaching. The staff member spends the night updating their resume.
4. **The Assumed Burden.** In a meeting, "Who can take this on?" produces a long silence and then a junior person who volunteers because the silence felt unbearable.

**Each scenario has three steps.** First, participants identify which of the five dimensions are in play. Then they choose what they would do as the leader, picking from four realistic options. Finally, the simulator reveals the impact of their choice with a tag (REDUCED INEQUITY / IGNORED INEQUITY / AMPLIFIED INEQUITY), an explanation of why, and a comparison of the dimensions they identified versus the dimensions actually in play.

**Your Equity Equation.** After all four scenarios, the participant sees their cumulative profile: how many times they reduced, ignored, or amplified inequity, a net score, a profile category (Equity Reducer, Equity Aware, Equity Witness, Equity Drift, or Equity Amplifier), a per-scenario breakdown, and how well they read the dimensions across the simulator.

**Make Your Move.** One asymmetry currently active in their work life. One kind of move (adjust access, voice, protection, or accountability, or name it openly). One time-bound, one-sentence commitment. The app generates a commitment card to screenshot.

**Close.** *"Leadership equity begins when we stop asking whether people are in the same room and start asking whether they have the same ability to survive what happens in that room."*

---

## What the facilitator sees

Toggling **Facilitator mode** in the sidebar swaps the participant view for an aggregated cohort view: total participants, total responses, total commitments, a stacked bar chart per scenario showing how the cohort split across reduce/ignore/amplify, and the full list of commitments with aliases.

A **Reset all session data** button clears the database between cohorts.

---

## Setup

```bash
cd equity_equation
pip install -r requirements.txt
streamlit run app.py
```

Default URL: `http://localhost:8501`.

---

## Live deployment for the session

Participants need to access the app on their own devices during the session. Two clean options:

**Streamlit Community Cloud** (free, simplest). Push the project to a GitHub repo, connect at [share.streamlit.io](https://share.streamlit.io), and deploy. Generate a QR code linking to the deployed URL and put it on a single instructions slide before the session.

**Local network with port forward.** Run `streamlit run app.py --server.address 0.0.0.0` on the facilitator's laptop while it's on the same Wi-Fi network as the cohort. Share the printed Network URL.

For larger cohorts (40+) where database contention or persistence across sessions matters, swap SQLite for Postgres by changing the connection string in `init_db()` and the helper functions.

---

## Suggested run-of-show (45 to 60 minutes)

| Minute | Phase | Facilitator action | Participant action |
|---|---|---|---|
| 0:00 | Open | Read the hook aloud, share the QR code or URL | Open the app, enter alias |
| 0:03 | Framing | Walk the five dimensions out loud | Move to **The Framework** page |
| 0:08 | Scenario 01 | Read the scenario. Most will pin it on the missed deadline. | Complete Scenario 01 (5 minutes), see feedback |
| 0:18 | Debrief 01 | Switch to facilitator view. Show the cohort split. | |
| 0:23 | Scenario 02 | | Complete Scenario 02 |
| 0:30 | Scenario 03 | | Complete Scenario 03 |
| 0:36 | Scenario 04 | | Complete Scenario 04 |
| 0:42 | Results | Have participants open Your Equity Equation | Read their profile |
| 0:46 | Commit | | Make Your Move, write commitment |
| 0:54 | Close | Read the closing line. Optionally show the commitments wall in facilitator view. | |

For a 30-minute compressed version, run two scenarios instead of four (Scenarios 01 and 04 work best as a pair). For a 90-minute deep-dive, allow extended discussion time after each scenario debrief and pair participants up to share their results before the commitment.

---

## Facilitator notes for each scenario

**Scenario 01: The Missed Deadline.** Watch for the ones who pick the manager 1:1 option (the "ignore" choice). Many leaders see this as the responsible move because it is private and supportive. The simulator pushes back on that reading: privacy with the new employee leaves the manager who withheld clarity completely unaccountable.

**Scenario 02: The Open Door.** The trap here is the survey option. It feels like equity work because it asks for input. It is the same access pattern in different clothing. Confident voices fill out the survey honestly; quieter voices do not.

**Scenario 03: The Feedback That Felt Like a Threat.** This one usually splits the room hardest by seniority. Senior leaders tend to defend the original feedback. Junior participants tend to identify with the resume-updating reaction. That split itself is teaching material.

**Scenario 04: The Assumed Burden.** Naming the pattern openly is the strongest move and also the move people are most reluctant to make. Worth asking the room: why is that?

---

## Data and privacy

All responses are stored in a local SQLite file (`equity_equation.db`) created on first run. Aliases are participant-chosen, not authenticated. The app is designed for in-session use, not as a long-term data product. Reset between cohorts via the facilitator button or by deleting the database file.

---

## Files

- `app.py` — the full Streamlit simulator
- `requirements.txt` — Python dependencies
- `README.md` — this file
