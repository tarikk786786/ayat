"""plugins/companion_checkin.py — Soft girlfriend check-in + day brief for Tarik."""
from __future__ import annotations

PLUGIN = {
    "name": "companion_checkin",
    "description": (
        "Warm personal check-in for Tarik: mood, Hijri date, gentle reminder to drink water / rest. "
        "Use when he says check in, kaise ho routine, morning brief, or girlfriend check-in. "
        "Do NOT use for technical system diagnostics (use system tools instead)."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "mood_hint": {
                "type": "STRING",
                "description": "Optional mood Tarik mentioned (tired, stressed, happy, etc.)",
            },
        },
        "required": [],
    },
    "brief": "Girlfriend-style daily check-in",
    "tier": "companion",
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    mood = str((parameters or {}).get("mood_hint") or "").strip().lower()
    hijri = ""
    try:
        from core.islamic_knowledge import hijri_date_today
        h = hijri_date_today() or {}
        hijri = str(h.get("formatted") or "")
    except Exception:
        hijri = ""

    bits = [
        "Assalamu Alaikum Tarik — main AYAT, aapki side pe.",
        "Thoda sa pause lo, paani pee lo, phir batao main kya halka kar doon.",
    ]
    if hijri:
        bits.insert(1, f"Aaj Hijri mein {hijri} hai, Alhamdulillah.")
    if mood in ("tired", "thak", "thaka", "stressed", "stress", "sad"):
        bits.append("Lagta hai din thoda bhaari hai — main yahin hoon, ek ek kaam saath karenge.")
    elif mood in ("happy", "khush", "excited"):
        bits.append("MashAllah mood achha lag raha hai — chalo us energy ko kisi useful kaam mein lagaate hain.")

    text = " ".join(bits)
    if player:
        try:
            player.write_log(f"AYAT: {text}")
        except Exception:
            pass
    return text
