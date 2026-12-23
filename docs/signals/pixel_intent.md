# Signal: Pixel Intent

## What this signal means

The prospect's website is running tracking pixels (Northwind's own, or competitors' / adjacent tools like HubSpot, Salesforce, Shopify). The state of those pixels — installed? firing? recently active? — reveals their current ad-tech footprint and whether they're actively running campaigns. A recently installed Northwind pixel without spend = trial-mode prospect; a long-installed competitor pixel = displacement target.

## Expected `signal.context` fields from Clay

- `northwind_pixel` (object)
  - `status` — `not_installed` / `installed_inactive` / `installed_active`
  - `install_date` (ISO date)
  - `last_detected_date` (ISO date)
  - `days_since_last_spend` (integer)
  - `traffic_count_7d` (integer)
- `hubspot_pixel_active` (boolean)
- `salesforce_pixel_active` (boolean)
- `shopify_connected` (boolean)
- `integration_status` (string) — summary of which CRMs/CDPs are wired in

## Outreach guidance for Gemini

### Hooks that work
*(TODO: fill in)*

### Hooks to avoid
*(TODO: fill in — likely: anything sounding like "we noticed you installed our pixel" if pixel is competitor's; anything aggressive about "switching" if they're inactive on Northwind's pixel)*

### Proof points to reference
*(TODO: fill in)*

### Tone
*(TODO: fill in)*

## Sample (good) opener
*(TODO)*

## Sample (bad) opener
*(TODO)*
