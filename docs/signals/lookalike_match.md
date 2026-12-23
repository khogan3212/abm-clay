# Signal: Lookalike Match

## What this signal means

The prospect company strongly resembles an existing Northwind customer along multiple dimensions (vertical, size, geography, tech stack, growth profile). Useful as a hook because we can reference a peer they likely respect or compete with — "companies like you" is generic, but "here's what [specific peer in your space] did" is sharp.

## Expected `signal.context` fields from Clay

- `match_score` (number, 0-100) — confidence
- `matching_customer_name` (string) — the existing Northwind customer they match
- `shared_attributes` (array of strings) — e.g. `["b2b_saas", "100-500_employees", "north_america", "shopify_plus", "post_series_b"]`
- `reasoning` (string) — short explanation of why they match
- `customer_story` (string) — what we can say publicly about the matching customer
- `vertical` (string)
- `company_size` (string) — e.g. `100-500_employees`
- `geography` (string)
- `products_in_common` (array, optional) — which Northwind modules the matching customer uses
- `tenure_of_matching_customer` (integer months)

## Outreach guidance for Gemini

### Hooks that work
*(TODO: lead with the customer story specifically — what the matching customer did/got; only name the matching customer if `customer_story` indicates they're a public reference; otherwise describe by attributes)*

### Hooks to avoid
*(TODO: don't say "companies like you" generically — that's the opposite of personalization; don't claim a result the matching customer didn't actually achieve)*

### Proof points to reference
*(TODO: the matching customer's story — but only what's been approved for public reference)*

### Tone
*(TODO: peer-referencing without name-dropping)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
