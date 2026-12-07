---
name: ayat-audio-intelligence
description: Real microphone/speaker discovery, local SNR/clipping calibration, 5 audio profiles, privacy-preserving device routing, and permanent Tarik Islam pronunciation rules.
---

# AYAT Audio Intelligence

Real microphone/speaker discovery, local SNR/clipping calibration, 5 audio profiles, and privacy-preserving device routing.

## Permanent User Name Pronunciation Rule
- **Display Name:** `Tarik Islam` (alternative: `Tariq Islam`) — NEVER mutate `display_text`, chat history, or memory to phonetic spellings.
- **Canonical Speech Pronunciation:** `TAA-rik Islam` (`तारिक़ इस्लाम` for `hi-IN`, `طارق اسلام` for `ur-IN`, `Tah-rik Islam` for `en-IN`, IPA `ˈt̪ɑː.rɪk ɪsˈlɑːm` for Azure SSML).
- Always route TTS synthesis through `core/pronunciation.py` (`apply_pronunciation`). Never let an LLM overwrite `config/pronunciation.json`.
