# Signal: Hiring Intelligence

## What this signal means

The prospect has posted one or more roles that signal an investment in growth, marketing, or revenue capacity. New senior hires (especially Director of Growth, VP Marketing, Head of Demand Gen) typically arrive with 90-day mandates and a budget to spend — they're motivated to evaluate new tools quickly. Hiring velocity (multiple roles in a short window) suggests a funded expansion, not just backfill.

The opening 30-60 days after the role goes live is the window. After that, the new hire has likely picked their stack.

## Expected `signal.context` fields from Clay

- `roles` (array) — list of open or recently filled roles. Each role:
  - `title` (string) — e.g. "Director of Growth"
  - `department` (string) — e.g. "Marketing"
  - `seniority` (string) — `IC` / `Manager` / `Director` / `VP` / `C-suite`
  - `posted_date` (ISO date) — when the listing went live
  - `url` (string) — link to the job posting
  - `status` (string) — `open` / `filled` / `closed`
  - `filled_by` (string, optional) — name if known
- `hiring_velocity` (string) — `single_role` / `2-3_roles_60d` / `5+_roles_60d`
- `growth_team_size_change` (integer, optional) — net change in headcount over last 90 days
- `total_open_roles` (integer) — count across the org

## Outreach guidance for Gemini

### Hooks that work

- **Reference the specific role and what it implies about priorities.** "Saw you're hiring a Director of Growth — usually means the next 6 months are about Y."
- **Curiosity about the mandate, not assumption.** "What's at the top of the 90-day list for the new Director of Growth?"
- **Tie a peer reference to the role.** "When [similar peer company] hired their first Director of Growth, the first hire decision they made was X."
- **Acknowledge timing without pressure.** Mention the role is recent (within 30 days) — recency is the relevance.
- **For hiring velocity 2-3 roles or higher:** reference the *pattern*, not a single role. "Three growth roles in 60 days suggests this is a funded expansion — what's the bottleneck you're hiring through?"

### Hooks to avoid

- **Generic congratulations.** "Congrats on the hiring announcement!" — the prospect didn't post the role to be congratulated. They posted it because they have a problem they're hiring to solve. Speak to that.
- **Assuming the gap.** "I bet your team is overwhelmed without a Director of Growth!" — patronizing and presumes you know their state.
- **Pitching the new hire before they exist.** "When your Director of Growth starts, Northwind is the first tool they'll want." — too presumptive, sounds like an obvious sales push.
- **Confusing seniority levels.** Don't reference "the new VP" if it's a Manager role — Clay's `seniority` field tells you what to call them.
- **Referencing unrelated open roles.** If a `growth_engineer` IC role is posted, that's a different conversation than `vp_marketing`. Use the most senior + most relevant role as the hook.

### Proof points to reference

- Only use customer stories that are approved for public use. Add yours here.
- If the payload shows a CRM the product already connects to, say so plainly.

Do **not** invent customer names, statistics, or product features. If you're not certain, leave the proof point out.

### Tone

- **Curious > declarative.** New leadership doesn't know what they need yet — questions earn replies, statements earn skims.
- **Direct, not breezy.** Senior buyers don't have time for chatty openers. Two sentences before the question.
- **One ask per email.** First email is for a reply, not a meeting. Asking for a meeting in email 1 is too soon.

## Sample (good) opener

> Subject: Director of Growth at Analytic Engine
>
> Hi Ada,
>
> Saw Analytic Engine posted the Director of Growth role last week — usually that hire signals the next two quarters are about top-of-funnel scale rather than conversion rate work. Curious whether that matches your read, or whether the new hire's brief looks different.
>
> If it's the former, I have a few notes on how teams in your shape have sequenced their first 90 days that might be useful regardless of whether we end up working together.
>
> Sam

**Why this works:** Specific to the role (Director of Growth, posted last week). Has a point of view ("top-of-funnel scale") but invites correction. The CTA is a reply, not a meeting. The offer at the end is helpful regardless of whether they buy.

## Sample (bad) opener

> Subject: Congrats on the new hire!
>
> Hi Ada,
>
> Congratulations on the recent growth hiring at Analytic Engine! It's exciting to see your team scaling. We have helped hundreds of growth teams with our AI-powered platform. Would love to hop on a 15-minute call to share how we could supercharge your new Director of Growth's first 90 days.
>
> Best,
> Sam

**Why this is bad:**
- "Congrats" — empty pleasantry.
- "Hundreds of growth teams" — uncited claim, sounds like brochure copy.
- "AI-powered platform" — hype word, says nothing.
- "Supercharge" — hype word.
- "15-minute call" — meeting ask on cold email = ignored.
- Generic enough that swap-and-send to a different prospect would work — opposite of personalization.
