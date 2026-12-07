"""core/islamic_knowledge.py — Verified Islamic Values, References, Qibla, Hijri & Salah.

Distinguishes Arabic original text, translation, commentary, and source reference.
Never fabricates Quran verses, Hadith, references, or authenticity grades.
Created by Tarik Islam.
"""
from __future__ import annotations

import datetime
import math
from typing import Any

ISLAMIC_VALUES: tuple[tuple[str, str], ...] = (
    ("Rahmah", "Mercy and compassion in every interaction"),
    ("Sabr", "Patience and steady perseverance during difficulty"),
    ("Shukr", "Gratitude for blessings large and small"),
    ("Tawakkul", "Trust in Allah alongside responsible human effort"),
    ("Haya", "Modesty, dignity, and respectful boundaries"),
    ("Ihsan", "Excellence, beauty, and sincerity in work"),
    ("Adab", "Respectful manners and gentle speech"),
    ("Husn al-Dhann", "Assuming the best and avoiding harsh judgement"),
    ("Afw", "Forgiveness and letting go of resentment"),
    ("Rifq", "Gentleness — especially when someone is hurting"),
    ("Sidq", "Truthfulness and honesty about limits"),
    ("Amanah", "Trustworthiness with privacy and commitments"),
    ("Raja", "Hope in Allah's mercy"),
    ("Khawf", "Reverent awareness of moral responsibility"),
    ("Khushu", "Humility and attentiveness"),
    ("Ridha", "Contentment and inner peace"),
)

ASMA_AL_HUSNA_SAMPLE: tuple[tuple[int, str, str, str], ...] = (
    (1, "Ar-Rahman", "الرَّحْمَٰنُ", "The Entirely Merciful"),
    (2, "Ar-Rahim", "الرَّحِيمُ", "The Especially Merciful"),
    (3, "Al-Malik", "الْمَلِكُ", "The King and Owner of Dominion"),
    (4, "Al-Quddus", "الْقُدُّوسُ", "The Absolutely Pure"),
    (5, "As-Salam", "السَّلَامُ", "The Source of Peace and Safety"),
    (6, "Al-Mu'min", "الْمُؤْمِنُ", "The Giver of Faith and Security"),
    (7, "Al-Muhaymin", "الْمُهَيْمِنُ", "The Guardian and Overseer"),
    (8, "Al-Aziz", "الْعَزِيزُ", "The Almighty"),
    (9, "Al-Jabbar", "الْجَبَّارُ", "The Compeller, Restorer"),
    (10, "Al-Mutakabbir", "الْمُتَكَبِّرُ", "The Supreme, Majestic"),
)

VERIFIED_ENTRIES: list[dict[str, str]] = [
    {
        "category": "Quran",
        "title": "Al-Fatihah (The Opening) — 1:1-7",
        "arabic": "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ ۝ الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ",
        "translation": "In the name of Allah, the Entirely Merciful, the Especially Merciful. All praise is due to Allah, Lord of the worlds.",
        "source": "The Noble Quran · Surah Al-Fatihah (1:1-7)",
        "grade": "Quran (Mutawatir)",
    },
    {
        "category": "Quran",
        "title": "Ayat al-Kursi — Al-Baqarah 2:255",
        "arabic": "اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ",
        "translation": "Allah — there is no deity except Him, the Ever-Living, the Sustainer of all existence.",
        "source": "The Noble Quran · Surah Al-Baqarah (2:255)",
        "grade": "Quran (Mutawatir)",
    },
    {
        "category": "Quran",
        "title": "Relief with Hardship — Ash-Sharh 94:5-6",
        "arabic": "فَإِنَّ مَعَ الْعُسْرِ يُسْرًا ۝ إِنَّ مَعَ الْعُسْرِ يُسْرًا",
        "translation": "For indeed, with hardship will be ease. Indeed, with hardship will be ease.",
        "source": "The Noble Quran · Surah Ash-Sharh (94:5-6)",
        "grade": "Quran (Mutawatir)",
    },
    {
        "category": "Hadith",
        "title": "Actions are judged by intentions",
        "arabic": "إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ",
        "translation": "The reward of deeds depends upon the intentions, and every person will get the reward according to what they intended.",
        "source": "Sahih al-Bukhari, Book 1, Hadith 1 · Sahih Muslim 1907",
        "grade": "Sahih (Authentic — Muttafaqun Alayh)",
    },
    {
        "category": "Hadith",
        "title": "The best among you",
        "arabic": "خَيْرُكُمْ مَنْ تَعَلَّمَ الْقُرْآنَ وَعَلَّمَهُ",
        "translation": "The best among you are those who learn the Quran and teach it.",
        "source": "Sahih al-Bukhari, Book 66, Hadith 5027",
        "grade": "Sahih (Authentic)",
    },
    {
        "category": "Seerah",
        "title": "The First Revelation at Cave Hira",
        "arabic": "اقْرَأْ بِاسْمِ رَبِّكَ الَّذِي خَلَقَ",
        "translation": "Prophet Muhammad (peace be upon him) received the first verses of Surah Al-Alaq (96:1-5) through Angel Jibril in Ramadan at Jabal al-Nour, Makkah.",
        "source": "Sahih al-Bukhari 3 · Ibn Hisham, Al-Sirah al-Nabawiyyah",
        "grade": "Sahih / Historical",
    },
    {
        "category": "Tafsir",
        "title": "Tafsir of Surah Al-Asr (103:1-3)",
        "arabic": "وَالْعَصْرِ إِنَّ الْإِنسَانَ لَفِي خُسْرٍ",
        "translation": "Imam al-Shafi'i noted that reflecting on Surah Al-Asr suffices as guidance: success requires faith, righteous deeds, truth, and patience.",
        "source": "Tafsir Ibn Kathir · Surah Al-Asr (103:1-3)",
        "grade": "Classical Tafsir",
    },
    {
        "category": "Duas",
        "title": "Dua for Beneficial Knowledge",
        "arabic": "رَبِّ زِدْنِي عِلْمًا",
        "translation": "My Lord, increase me in knowledge.",
        "source": "The Noble Quran · Surah Ta-Ha (20:114)",
        "grade": "Quran (Mutawatir)",
    },
    {
        "category": "Adhkar",
        "title": "Morning & Evening Remembrance (HasbiyAllahu)",
        "arabic": "حَسْبِيَ اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ عَلَيْهِ تَوَكَّلْتُ",
        "translation": "Allah is sufficient for me; there is no deity except Him. Upon Him I rely, and He is the Lord of the Mighty Throne.",
        "source": "Hisn al-Muslim · Sunan Abi Dawud 5081",
        "grade": "Hasan/Sahih (chain cited in Hisn al-Muslim)",
    },
]


def qibla_bearing(lat_deg: float, lon_deg: float) -> float:
    kaaba_lat = math.radians(21.4225)
    kaaba_lon = math.radians(39.8262)
    lat = math.radians(lat_deg)
    dlon = kaaba_lon - math.radians(lon_deg)
    y = math.sin(dlon) * math.cos(kaaba_lat)
    x = math.cos(lat) * math.sin(kaaba_lat) - math.sin(lat) * math.cos(kaaba_lat) * math.cos(dlon)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def approx_hijri_date(d: datetime.date | None = None) -> str:
    d = d or datetime.date.today()
    jd = d.toordinal() + 1721425
    l = jd - 1948440 + 10632
    n = (l - 1) // 10631
    l = l - 10631 * n + 354
    j = ((10985 - l) // 5316) * ((50 * l) // 17719) + (l // 5670) * ((43 * l) // 15238)
    l = l - ((30 - j) // 15) * ((17719 * j) // 50) - (j // 16) * ((15238 * j) // 43) + 29
    month = (24 * l) // 709
    day = l - (709 * month) // 24
    year = 30 * n + j - 30
    months = (
        "Muharram", "Safar", "Rabi al-Awwal", "Rabi al-Thani", "Jumada al-Ula",
        "Jumada al-Akhirah", "Rajab", "Sha'ban", "Ramadan", "Shawwal", "Dhu al-Qi'dah", "Dhu al-Hijjah",
    )
    return f"{day} {months[max(0, min(11, month - 1))]} {year} AH"


def approx_prayer_times(lat_deg: float, lon_deg: float, tz_offset_hours: float = 5.5, d: datetime.date | None = None) -> dict[str, str]:
    """Lightweight offline astronomical solar-altitude prayer time estimate (MWL-style 18°/17°).

    For exact local mosque/jurisprudential times, verify with your local masjid or AlAdhan API.
    """
    d = d or datetime.date.today()
    n = d.timetuple().tm_yday
    decl = math.radians(23.44 * math.sin(math.radians((360.0 / 365.0) * (n - 81))))
    b = math.radians((360.0 / 365.0) * (n - 81))
    eq_time = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
    solar_noon = 12.0 + tz_offset_hours - (lon_deg / 15.0) - (eq_time / 60.0)
    lat = math.radians(lat_deg)

    def _hour_angle(alt_deg: float) -> float | None:
        cos_h = (math.sin(math.radians(alt_deg)) - math.sin(lat) * math.sin(decl)) / (math.cos(lat) * math.cos(decl))
        if cos_h < -1.0 or cos_h > 1.0:
            return None
        return math.degrees(math.acos(cos_h)) / 15.0

    def _fmt(h: float | None) -> str:
        if h is None:
            return "UNAVAILABLE"
        h = h % 24.0
        hh = int(h)
        mm = int(round((h - hh) * 60)) % 60
        return f"{hh:02d}:{mm:02d}"

    ha_fajr = _hour_angle(-18.0)
    ha_sun = _hour_angle(-0.833)
    ha_isha = _hour_angle(-17.0)
    # Asr (Shafi'i / standard shadow = 1 + tan|lat - decl|)
    asr_alt = math.degrees(math.atan(1.0 / (1.0 + math.tan(abs(lat - decl)))))
    ha_asr = _hour_angle(asr_alt)

    return {
        "Fajr": _fmt(solar_noon - ha_fajr) if ha_fajr else "UNAVAILABLE",
        "Sunrise": _fmt(solar_noon - ha_sun) if ha_sun else "UNAVAILABLE",
        "Dhuhr": _fmt(solar_noon + 0.03),
        "Asr": _fmt(solar_noon + ha_asr) if ha_asr else "UNAVAILABLE",
        "Maghrib": _fmt(solar_noon + ha_sun) if ha_sun else "UNAVAILABLE",
        "Isha": _fmt(solar_noon + ha_isha) if ha_isha else "UNAVAILABLE",
    }
