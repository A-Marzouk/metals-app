# Metals

A small gold/silver tracker web app. Live spot prices in CAD from gold-api.com; daily history refreshed by the
`publish` workflow. The holdings file is encrypted (AES-256-GCM, PBKDF2-SHA256 600k) and is unlocked in the
browser with a passcode; nothing readable about the holdings is stored here.
