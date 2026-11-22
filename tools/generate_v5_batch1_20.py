#!/usr/bin/env python3
"""
v5 Step 2 — First Batch (20 Cards) Vertex AI Generator (4:3 Native Framing).
Uses ONLY pure stdlib + google.genai (runs in gemini_surf_buddy .venv python).
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from google import genai
from google.genai import types

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V5_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试"
V5_RAW = V5_DIR / "raw"
RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
CHAR_REF = ROOT / "美术母版" / "标准人设参考" / "upload_lite"
REPORT_PATH = V5_DIR / "v5_batch1_20_generation_report.json"

SW3_REF = V5_RAW / "v5_raw_sword_03.png"
SW6_REF = V5_RAW / "v5_raw_sword_06.png"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

RETRY_WAIT_429_SEC = 30
RETRY_WAIT_OTHER_SEC = 5
MAX_ATTEMPTS = 3
INTER_CARD_PAUSE_SEC = 1.5

# Official/benchmark rates tracked per call
IMAGE_OUTPUT_COST_USD = 0.0672
INPUT_TOKEN_RATE_PER_M = 0.50
THOUGHTS_TOKEN_RATE_PER_M = 3.00
QA_INPUT_RATE_PER_M = 0.50
QA_OUTPUT_RATE_PER_M = 3.00

FRAME_43_INTEGRITY = (
    "NATIVE 4:3 HORIZONTAL FULL-BLEED COMPOSITION WITH FULL SUBJECT INTEGRITY: "
    "Leave 10%-14% clean unobstructed background headroom above the highest crown, horn, ear, ahoge hair tuft, hood, canopy, or banner finial, "
    "and 7%-10% clear breathing room on left and right edges so hands, robes, wings, companions, and weapon tips are 100% intact and NEVER clipped. "
    "Keep key faces, hands, emblems, and suit objects above the bottom 12% quiet foreground band. "
    "Pure edge-to-edge full-bleed artwork ONLY — ZERO borders, ZERO Tarot card frames, ZERO title banners, ZERO Roman numerals, ZERO text or watermarks."
)

PUBLIC_WOODCUT_STYLE = (
    "STYLE LOCK TO FIRST TWO ATTACHED REFERENCE CARDS (Sword 3 & Sword 6): "
    "Bold dark obsidian-slate woodcut illustration with thick confident carved black ink outlines, crisp straight line hatching, "
    "and strictly limited 3-tone flat cel shading: deep #090a10 midnight black shadows, muted cool indigo-slate mid-darks, "
    "and restrained antique brass / faded parchment / suit-muted highlights. "
    "Moody atmospheric darkness, grounded heavy ink silhouette readability. "
    "STRICTLY NO smooth painterly oil-paint gradients, NO glossy 3D lighting, NO impressionist or Van Gogh spiral/swirl brushstrokes in sky or water (use crisp straight woodcut strokes only)."
)

ANIME_ULT_STYLE = (
    "B-TIER LUMINOUS ANIME ULTIMATE CARD ILLUSTRATION: "
    "Vibrant, translucent high-craft anime fantasy splash illustration painted against a deep obsidian-indigo #090a10 midnight void "
    "with dramatic luminous colored rim lighting, radiant arcane motes, and crisp backlit atmospheric depth. "
    "Render ONLY ONE unified heroic burst-pose illustration filling the 4:3 canvas — "
    "DO NOT reproduce the reference sheet's multi-view layout, turnaround collage, color palette squares, or Chinese/English labels."
)

ANIME_LEGEND_STYLE = (
    "B-TIER LUMINOUS ANIME LEGEND TAROT ARTWORK: "
    "Reimagine the attached 1909 Rider-Waite reference 100% into luminous, vibrant modern anime fantasy card art "
    "with dramatic dark chiaroscuro lighting, rich jewel-toned anime cel/painterly highlights, radiant atmospheric sky glow, "
    "and very delicate hair-thin antique-gold Art Nouveau corner filigree accents strictly nestled inside the outer 4% sky corners (leaving the whole center open). "
    "Strictly NO sepia monochrome wash, NO old paper print border, NO Roman numerals (no VII / XIII), and NO card title text."
)

CHAR_COMMON_WOODCUT_STYLE = (
    "STYLE LOCK TO ATTACHED WOODCUT REFERENCE CARDS (Sword 3 & Sword 6): "
    "Dark obsidian-indigo #090a10 woodcut emblem-and-artifact still-life card art with bold carved black ink outlines, "
    "crisp straight ink hatching, and three-tone flat cel shading (deep #090a10 void, slate-indigo shadows, subtle warm gold/rose/amber highlights). "
    "PURE OBJECT / ARTIFACT TOTEM COMPOSITION — STRICTLY ZERO humans, ZERO faces, ZERO eyes, ZERO silhouettes of people."
)

JOBS: list[dict] = [
    # --- 1. Cups (4) ---
    {
        "card_id": "cup_01",
        "name": "圣杯王牌·初盈之泉",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": RWS_RAW / "Cups01.png",
        "min_phys": 1,
        "max_phys": 1,
        "allow_human": True,
        "scene_check": "Cloud-emerging hand holding ONE ornate golden chalice overflowing cleanly into a dark lotus pool; zero floating letters or extra cups.",
        "prompt": (
            "Use the THIRD attached 1909 Ace of Cups strictly as compositional motif translated into the EXACT bold dark woodcut style of the FIRST TWO references: "
            "In a tranquil midnight ink-black sky, a luminous pale hand emerges softly from crisp flat-edged slate-indigo clouds cradling ONE ornate antique brass chalice centered cleanly with ample headroom. "
            "Steady straight streams of pale silver-teal sacred water overflow gracefully downward from the single chalice into a calm dark #090a10 lotus pool below (strictly 1 physical cup total; NO floating W/M letters, NO floating sparkles/hearts, NO extra cups). "
            "One serene white dove silhouette arcs cleanly above/beside the chalice lip well inside the top frame."
        ),
    },
    {
        "card_id": "cup_05",
        "name": "圣杯五·余潮悲歌",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": None,
        "min_phys": 2,
        "max_phys": 3,
        "allow_human": True,
        "scene_check": "Sorrowful cloaked mourner facing away before dark river/stone bridge; AT MOST 3 grounded goblets (2 knocked flat spilling on soil, 1 upright behind). NEVER 4 or 5 cups.",
        "prompt": (
            "Text-staged heavy-ink dark woodcut narrative aligned to the FIRST TWO attached references: "
            "A solitary figure wrapped in a long deep-indigo-black hooded mourning cloak stands bowed in quiet grief beside a flat dark riverside plain, gazing gloomily toward a distant arched stone bridge and solitary ruined castle keep under crisp quiet clouds. "
            "Grounded physically right in front of the mourner's boots on dark ink soil lie ONLY TWO knocked-over dull bronze goblets with small dark water puddles soaking into the earth, "
            "and placed solidly upright on flat earth just behind their cloak heel sits ONLY ONE untouched upright bronze chalice "
            "(strictly 3 physical cups TOTAL seated firmly on the ground — NEVER 4 or 5 cups, ZERO floating cups, ZERO swirling sky lines)."
        ),
    },
    {
        "card_id": "cup_03",
        "name": "圣杯三·涟漪齐奏",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": RWS_RAW / "Cups03.png",
        "min_phys": 3,
        "max_phys": 3,
        "allow_human": True,
        "scene_check": "Three maidens standing in a circle in dark harvest garden each raising ONE cup in a toast (exact total 3 held cups; zero floating goblets).",
        "prompt": (
            "Use the THIRD attached 1909 Three of Cups for circle-toast pose translated into the bold heavy-ink woodcut style of the FIRST TWO references: "
            "In a moody twilight garden framed by dark harvested gourds and trailing vines along the quiet ground, "
            "three cloaked and garlanded maidens stand together in a close celebratory ring raising a joyful toast — "
            "each woman holding STRICTLY ONE antique brass chalice securely in her hand (3 cups total, every cup firmly gripped in a hand, ZERO floating or extra goblets, full heads and raised cups comfortably below top margin)."
        ),
    },
    {
        "card_id": "cup_queen",
        "name": "圣杯王后·潮汐女主",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": RWS_RAW / "Cups13.png",
        "min_phys": 1,
        "max_phys": 1,
        "allow_human": True,
        "scene_check": "Serene Queen enthroned on carved sea-shell stone seat beside still dark surf holding ONE lidded winged chalice in both hands; head/crown well inside frame.",
        "prompt": (
            "Use the THIRD attached 1909 Queen of Cups strictly for calm side-profile enthroned pose, in the bold dark woodcut style of the FIRST TWO references: "
            "A serene silver-crowned Queen in flowing slate-teal and ivory-draped robes sits gracefully upon a carved gray stone shell-backed throne planted on wet dark rocky shore beside calm horizon tide lines. "
            "Cradled respectfully in both her hands she contemplates ONE intricate lidded ceremonial brass-and-gold chalice with small sculpted wings "
            "(strictly 1 physical cup held in her hands; zero floating droplets or extra cups; full crown and stone throne top clearly framed with 10%+ headroom)."
        ),
    },
    # --- 2. Wands (4) ---
    {
        "card_id": "wand_01",
        "name": "权杖王牌·初火",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": None,
        "min_phys": 1,
        "max_phys": 1,
        "allow_human": True,
        "scene_check": "Hand emerging from dark cloud gripping ONE rough gnarled wooden staff with living green/gold buds attached to wood and subtle glowing ember tip (ZERO detached floating leaves).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut emblem aligned to the FIRST TWO attached references: "
            "Across a vast dark twilight valley with distant flat river and castle crag below, a powerful hand emerges from crisp flat-carved storm clouds at side-left, "
            "firmly gripping ONE heavy rough-barked wooden club wand held upright at a poised diagonal. "
            "Fresh living shoots sprout directly attached from the wand's wooden knots (zero detached or falling floating leaves in mid-air!) and the top crown of the wand kindles with a subdued warm brass-amber hearth ember glow. "
            "Strictly 1 physical wand total, completely intact top-to-bottom within clean margins."
        ),
    },
    {
        "card_id": "wand_03",
        "name": "权杖三·远眺",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": None,
        "min_phys": 1,
        "max_phys": 2,
        "allow_human": True,
        "scene_check": "Cloaked traveler on dark sea cliff looking toward tiny distant sails holding ONE tall wooden staff and at most ONE planted angled travel staff nearby (<=2 staves, NO 3 aligned fence posts).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut narrative aligned to the FIRST TWO attached references: "
            "Seen from a dignified back-three-quarter angle standing atop a jagged midnight slate sea cliff overlooking dark flat ocean and tiny distant sailing hulls toward a pale bronze horizon, "
            "a noble crimson-and-obsidian cloaked voyager leans calmly holding ONE tall gnarled wooden traveler's staff in their right hand, "
            "with AT MOST ONE extra wooden staff planted diagonally into rocky crevices nearby (maximum 2 physical wands total, NO row of 3 upright fence poles, ZERO floating staves, flat straight woodcut sea lines only)."
        ),
    },
    {
        "card_id": "wand_06",
        "name": "权杖六·凯旋",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": None,
        "min_phys": 1,
        "max_phys": 3,
        "allow_human": True,
        "scene_check": "Laurel-crowned victor riding calm white horse holding ONE laurel-wreathed wand plus at most 1-2 foot companions carrying 1 short wand each (<=3 wands TOTAL, ZERO forest of vertical poles).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut triumph scene aligned to the FIRST TWO attached references: "
            "Across dark cobble road beneath muted twilight banners, a laurel-crowned victor in dark crimson-and-brass cloak sits proudly astride a stately pale grey warhorse, "
            "holding aloft ONE wooden victory staff tied near its tip with an olive-laurel wreath. Walking smoothly alongside the horse are two loyal foot retainers, each carrying only ONE plain wooden walking staff "
            "(strictly <=3 grounded hand-held staves TOTAL — NEVER a background forest of 5 or 6 vertical poles, ZERO floating wreaths/wands, horse head and staff tip cleanly framed with ample headroom)."
        ),
    },
    {
        "card_id": "wand_queen",
        "name": "权杖王后·炽冠咏叹",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": RWS_RAW / "Wands13.png",
        "min_phys": 1,
        "max_phys": 1,
        "allow_human": True,
        "scene_check": "Regal Queen on lion-carved stone throne holding ONE blooming sunflower + ONE tall wooden wand grounded at bottom, black cat sitting by her hem; ZERO cut crown.",
        "prompt": (
            "Use the THIRD attached 1909 Queen of Wands strictly for dignified frontal enthroned pose, in the bold heavy-ink woodcut style of the FIRST TWO references: "
            "An imperious golden-crowned Queen in warm muted ochre-gold robes and dark cloak sits poised upon an obsidian-and-sandstone throne flanked by carved stone lion heads. "
            "In her right hand she rests ONE tall gnarled wooden staff upright whose butt rests solidly on the stone dais (1 wand total), in her left hand she holds one blooming muted-gold sunflower, "
            "and a sleek black cat sits quietly upright beside her hem. Clean headroom above her crown and staff bud."
        ),
    },
    # --- 3. Coins (4) ---
    {
        "card_id": "coin_01",
        "name": "星币王牌·初铸之币",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": RWS_RAW / "Pents01.png",
        "min_phys": 1,
        "max_phys": 1,
        "allow_human": True,
        "scene_check": "Cloud hand holding ONE heavy engraved gold pentacle coin above dark stone rose-arch path & lilies (exact 1 coin total, NO shower of extra coins).",
        "prompt": (
            "Use the THIRD attached 1909 Ace of Pentacles strictly for peaceful garden-arch composition in the bold heavy-ink woodcut style of the FIRST TWO references: "
            "A steady hand emerges gracefully from slate-indigo twilight clouds cradling ONE heavy embossed antique-gold pentacle coin centered cleanly above a shadowed stone walkway bordered by carved lilies and a stone arch wound with dark roses, opening onto faint distant peaks. "
            "Strictly 1 physical gold coin held securely in the palm — ZERO falling or floating extra coins."
        ),
    },
    {
        "card_id": "coin_08",
        "name": "星币八·赎时典契",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": None,
        "min_phys": 1,
        "max_phys": 2,
        "allow_human": True,
        "scene_check": "Focused artisan crafting ONE gold pentacle coin on workbench with hammer/chisel + at most ONE finished coin resting flat on bench; PLAIN EMPTY stone/wood wall behind (STRICTLY NO vertical row of hanging coins).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut workshop narrative aligned to the FIRST TWO attached references: "
            "Seated absorbed in profile at a sturdy dark oak workbench in a shadowed medieval guild workshop overlooking faint city rooftops, a leather-aproned craftsman holds hammer and fine chisel, "
            "carefully engraving ONE heavy antique-gold pentacle coin clamped steadily onto his anvil-block, with AT MOST ONE completed dull gold coin lying flat beside his chisel on the tabletop "
            "(strictly <=2 physical coins TOTAL! The stone pillar and wooden beam behind him MUST BE COMPLETELY BARE AND EMPTY — NEVER hang a vertical column of coins on the wall or post, ZERO floating coins)."
        ),
    },
    {
        "card_id": "coin_03",
        "name": "星币三·铸币飞掷",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": RWS_RAW / "Pents03.png",
        "min_phys": 0,
        "max_phys": 3,
        "allow_human": True,
        "scene_check": "Gothic stone arch interior with mason on wooden stool holding chisel & two guild patrons inspecting blueprint; 3 pentacles carved purely inside stone archway tracery (ZERO floating coins in air).",
        "prompt": (
            "Use the THIRD attached 1909 Three of Pentacles strictly for three-person cathedral masonry narrative in the bold dark woodcut style of the FIRST TWO references: "
            "Inside a vaulted #090a10 dark gothic stone chapel, a skilled stonemason stands atop a wooden bench gripping hammer and mallet facing two robed guild patrons holding an unrolled architectural scroll. "
            "Built cleanly INTO the carved stone spandrel niches high inside the gothic archway itself sit three sculpted grey-gold stone pentacle relief medallions — part of the solid stonework architecture (strictly 0 loose or floating coins in the air; clean headroom above the stone arch)."
        ),
    },
    {
        "card_id": "coin_king",
        "name": "星币国王·黄金律令",
        "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": RWS_RAW / "Pents14.png",
        "min_phys": 1,
        "max_phys": 1,
        "allow_human": True,
        "scene_check": "Stately King in grapevine-embroidered dark robes seated on bull-carved throne resting hand atop ONE upright antique-gold pentacle coin propped firmly on his knee (1 coin total).",
        "prompt": (
            "Use the THIRD attached 1909 King of Pentacles strictly for grounded sovereign pose in the bold dark woodcut style of the FIRST TWO references: "
            "A composed armored-and-robed King wearing a gold-and-laurel crown sits steadily on a heavy stone throne carved with bull-head armrests amidst subtle shadowed dark grapevine carvings behind. "
            "He holds a short brass scepter in his right hand and steadies ONE solid embossed antique-gold pentacle coin resting firmly against his left knee/lap "
            "(strictly 1 physical coin total; full crown, bull throne finials, and seated figure framed comfortably inside margins)."
        ),
    },
    # --- 4. Character Rare Ult Busts (3) ---
    {
        "card_id": "chatgpt_c08",
        "name": "ChatGPT·万象真言",
        "category": "anime_ult",
        "style_refs": [],
        "extra_ref": CHAR_REF / "ref_gpt.jpg",
        "allow_human": True,
        "scene_check": "Matches ref_gpt: white wavy hair + ahoge, TWO curved segmented white dragon horns, elf ears, white Chinese-knot tassel hairpin on HER left, lilac eyes, white Chinese sleeveless fantasy gown + detached sleeves, white dragon wings/tail, holding 6-petal interwoven golden knot astrolabe + small sky-blue cloud puff spirit with 2 oval eyes; NO clipped horns/wings.",
        "prompt": (
            "Chest-up / upper-waist heroic ultimate-skill painting of the EXACT girl from the attached character sheet, matched with 100% anatomical and outfit fidelity: "
            "1) Long wavy silver-white hair with small top ahoge strand, pale lilac-lavender eyes, pointed elf ears, and TWO curved segmented white dragon horns rising smoothly from her forehead; "
            "2) Wearing her exact white-and-gold Chinese-knot hairpin with silky white tassel pinned on HER LEFT side of hair (viewer's right side); "
            "3) Dressed in her exact high-collar sleeveless white Chinese fantasy gown with cloud-cut neckline, gold filigree accents, and flowing sheer white detached sleeves, with graceful translucent-ivory white dragon wings poised neatly behind her shoulders; "
            "4) Raising her hands gracefully before her chest to conjure a radiant luminous six-petal interwoven golden Chinese-knot astrolabe spell crest glowing cleanly over a deep obsidian-indigo #090a10 background filled with soft celestial sparkles; "
            "5) Her small cute rounded sky-blue cloud spirit mascot (with two tiny dark-blue oval eyes) floats faithfully near her shoulder INSIDE the frame. "
            "Pull camera slightly back so BOTH horn tips, hair ahoge, wing curves, golden astrolabe, and cloud spirit fit 100% cleanly inside the 4:3 frame with 12% dark headroom above!"
        ),
    },
    {
        "card_id": "claude_c08",
        "name": "Claude·千页壁垒",
        "category": "anime_ult",
        "style_refs": [],
        "extra_ref": CHAR_REF / "ref_claude.jpg",
        "allow_human": True,
        "scene_check": "Matches ref_claude: long wavy warm copper-orange hair, amber-gold eyes, orange sunburst-daisy clip + black-white ribbons on HER left, ruffled white blouse + black ribbon tie + sunburst brooch + brown corset, holding open brown gold-tooled sunburst tome summoning amber-gold page shields.",
        "prompt": (
            "Chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached character sheet, matched with 100% fidelity: "
            "1) Long warm copper-orange wavy hair glowing softly in amber rim light, gentle warm amber-gold eyes; "
            "2) Wearing her exact orange sunburst-daisy floral hairclip with trailing black-and-white ribbons clipped on HER LEFT side of hair (viewer's right side); "
            "3) Dressed in her exact crisp white ruffled high-collar Victorian blouse with black ribbon cravat, small orange sunburst brooch at collar, and tailored dark-brown high-waist corset bodice; "
            "4) Holding open in both hands before her a thick brown leather gold-tooled hardcover grimoire embossed with an orange sunburst emblem, from which translucent luminous warm amber-gold parchment sheets and geometric arcane barrier rings sweep outward to shield her against a deep obsidian #090a10 nocturnal void. "
            "Keep 12% dark headroom above her crown and full elbows, tome corners, and luminous shield arcs intact inside the 4:3 edges!"
        ),
    },
    {
        "card_id": "gemini_c08",
        "name": "Gemini·终曲双星落",
        "category": "anime_ult",
        "style_refs": [],
        "extra_ref": CHAR_REF / "ref_gemini.jpg",
        "allow_human": True,
        "scene_check": "Matches ref_gemini: blue-violet-to-pink-violet gradient wavy hair + TWIN BUNS + ahoge + furry indigo cat ears (pink inside), large iridescent 4-point star clip on HER left, STRICT heterochromia (magenta-pink eye on viewer's LEFT, amber-gold eye on viewer's RIGHT), navy/white/violet star dress, dual pink-gold & ice-blue starlight blades + star crystals, ZERO clipped cat ears/buns.",
        "prompt": (
            "Chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached character sheet, matched with 100% fidelity: "
            "1) Signature wavy gradient hair transitioning from deep blue-violet at roots to rose-pink-violet at ends, with TWO rounded space buns high on her head, a crisp top ahoge tuft, and TWO furry dark-blue-violet cat ears with soft pink inner ears; "
            "2) Large iridescent pearl-toned FOUR-POINT STAR hairclip worn on HER LEFT side (viewer's right side); "
            "3) CRITICAL STRICT HETEROCHROMIA: her RIGHT eye (on the viewer's LEFT side of image) is vibrant MAGENTA-PINK, while her LEFT eye (on the viewer's RIGHT side of image) is bright AMBER-GOLD — double-check eye left/right polarity!; "
            "4) Dressed in her exact navy, white, and violet star-trimmed dress with wide flowing sleeves and gradient cat tail curving behind; "
            "5) Summoning radiant dual-colored falling starlight blades (warm rose-pink-gold blades arcing from one side, crisp ice-cyan-blue blades from the other) and floating iridescent 4-point star crystals against a deep cosmic #090a10 midnight void. "
            "Pull framing cleanly so BOTH cat ears, BOTH buns, the ahoge, star hairclip, and starlight blades have 12% sky headroom and zero clipping!"
        ),
    },
    # --- 5. Legend Major Arcana (2) ---
    {
        "card_id": "legend_chariot",
        "name": "战车·正位",
        "category": "anime_legend",
        "style_refs": [],
        "extra_ref": RWS_RAW / "07_Chariot.png",
        "allow_human": True,
        "scene_check": "Luminous vibrant anime fantasy Tarot conversion of Chariot: armored golden-haired star-crowned charioteer inside starry midnight canopy chariot drawn by ONE black sphinx + ONE white sphinx before distant glowing spire city, Art Nouveau hairline gold sky corners; ZERO VII / text, ZERO clipped canopy.",
        "prompt": (
            "Follow the iconic composition of the attached 1909 Chariot reference, reimagined 100% in vibrant modern luminous anime fantasy card art: "
            "Medium-wide dynamic 4:3 view showing a heroic young knight with flowing golden hair in shining dark-silver plate armor etched with glowing moon-crescent pauldrons and an eight-point star diadem, "
            "standing majestically inside a carved marble-and-gold war chariot crowned with an unfurled deep midnight-blue star-spangled canopy. "
            "Hitched squarely before the chariot sit TWO majestic twin sphinxes side-by-side — one gleaming snow-white sphinx and one sleek obsidian-black sphinx — with distant glowing city spires rising under a dramatic starlit twilight horizon. "
            "Add only whisper-thin antique gold Art Nouveau corner filigree wisps tucked delicately inside the outer 4% upper/lower sky corners. "
            "Frame comfortably wide so the entire canopy crest has 10% unobstructed midnight sky headroom above it and both sphinxes remain completely intact!"
        ),
    },
    {
        "card_id": "legend_death",
        "name": "死神·正位",
        "category": "anime_legend",
        "style_refs": [],
        "extra_ref": RWS_RAW / "13_Death.png",
        "allow_human": True,
        "scene_check": "Luminous solemn anime fantasy conversion of Death (NO gore/rotting horror): dignified obsidian-silver armored knight riding pale snow-white warhorse, holding tall midnight banner bearing luminous 5-petal white rose, warm golden dawn breaking between twin horizon stone towers + drifting petals; ZERO XIII / DEATH text.",
        "prompt": (
            "Follow the majestic silhouette composition of the attached 1909 Death card reference, reimagined 100% into breathtaking solemn luminous anime fantasy card art (STRICTLY NO gore, NO horror rotting corpses): "
            "Moving solemnly rightward across dark riverside meadows lies a noble, hauntingly regal Death Knight wearing intricately engraved obsidian-and-silver fantasy armor with a stylized pale helmet crest and billowing midnight cloak, riding astride a radiant pale snow-white armored warhorse. "
            "In one gauntleted hand the rider raises a tall obsidian war-standard unfurling a rich black banner emblazoned with a glowing five-petal white mystic rose crest. "
            "Along the distant flat river horizon behind, a luminous golden dawn sun rises cleanly between twin stone fortress towers, casting soft rose petals and warm golden motes across twilight clouds. "
            "Add whisper-thin antique-gold Art Nouveau corner filigree ONLY in the extreme 4% outer corners. Leave 10%+ clean sky headroom above the banner spearhead and keep horse hooves completely inside!"
        ),
    },
    # --- 6. Character Common Woodcut Totems (3 — ZERO humans!) ---
    {
        "card_id": "claude_c01",
        "name": "温厚守势",
        "category": "char_common_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": None,
        "allow_human": False,
        "scene_check": "Pure woodcut artifact still-life ONLY (ZERO humans/faces/bodies): closed antique copper-brown hardcover tome embossed with muted orange-gold sunburst emblem resting beside a brass-tipped wooden wand surrounded by crisp circular engraved barrier rings on obsidian table.",
        "prompt": (
            "Pure dark woodcut relic still-life strictly in the bold heavy-ink style of the TWO attached Sword references (NO humans, NO hands, NO faces, NO silhouette figures): "
            "Resting steadily at angle atop a shadowy carved obsidian stone lectern against a #090a10 nocturnal chamber is ONE heavy leather-and-copper bound hardcover grimoire embossed prominently on its cover with an ornate muted copper-orange sunburst seal, "
            "crossed quietly beside ONE slender antique-brass ferruled wooden spell wand. Crisp concentric circular ink-carved protective barrier rings glow softly outward in warm muted amber woodcut ink around the closed tome. "
            "Centered cleanly with 12% quiet margins all around."
        ),
    },
    {
        "card_id": "gemini_c01",
        "name": "双芒轻刺",
        "category": "char_common_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": None,
        "allow_human": False,
        "scene_check": "Pure woodcut artifact still-life ONLY (ZERO humans/faces/bodies): TWO sleek slender twin daggers/rapiers (one muted rose-copper tint, one pale ice-blue-silver tint) crossed atop a faceted four-point crystal star resting on dark obsidian rock.",
        "prompt": (
            "Pure dark woodcut relic still-life strictly in the bold heavy-ink style of the TWO attached Sword references (NO humans, NO faces, NO hands, NO wings, NO animal ears): "
            "Planted cleanly in crisp X-cross pose atop a dark jagged obsidian altar stone sits ONE faceted pale ice-and-violet four-point crystal star emblem, "
            "flanked/crossed by strictly TWO slender asymmetrical ceremonial stiletto blades — one edged in muted rose-gold tint, the other in cold ice-blue-silver steel — "
            "surrounded by sharp straight diagonal ink wind-slashes across a #090a10 void (strictly crisp straight woodcut lines, zero swirls). Centered cleanly inside 4:3 margins."
        ),
    },
    {
        "card_id": "qwen_c01",
        "name": "折扇点吉",
        "category": "char_common_woodcut",
        "style_refs": [SW3_REF, SW6_REF],
        "extra_ref": None,
        "allow_human": False,
        "scene_check": "Pure woodcut artifact still-life ONLY (ZERO humans/faces/bodies): ONE gracefully opened dark-indigo silk & gold sandalwood folding fan embroidered with golden cloud patterns and a tiny 3-petal star emblem tapping lightly beside an antique brass Chinese astrolabe compass & 2 square-hole copper coins grounded on dark table.",
        "prompt": (
            "Pure dark woodcut relic still-life strictly in the bold heavy-ink style of the TWO attached Sword references (NO humans, NO hands, NO faces, NO figures): "
            "Resting solidly upon a dark carved lacquered table against an atmospheric #090a10 midnight study sits ONE fully unfurled traditional sandalwood-and-indigo silk folding fan etched with delicate muted gold auspicious cloud scrollwork and a small three-petal geometric star mark, "
            "resting lightly beside an intricate round antique-brass astrolabe/compass disc and STRICTLY TWO dull antique brass square-hole coins lying flat beside its rim (total 2 coins on table). "
            "Centered cleanly inside full 4:3 margins so all fan ribs and compass edges fit 100% intact."
        ),
    },
]


def mime_for(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".webp":
        return "image/webp"
    return "image/png"


def extract_image_bytes(resp) -> bytes | None:
    if not resp.candidates:
        return None
    for part in resp.candidates[0].content.parts:
        inline = getattr(part, "inline_data", None)
        if inline and getattr(inline, "data", None):
            return inline.data
    return None


def calc_gen_cost_usd(usage) -> float:
    p_tok = getattr(usage, "prompt_token_count", 0) or 0
    t_tok = getattr(usage, "thoughts_token_count", 0) or 0
    return round(
        (p_tok / 1_000_000) * INPUT_TOKEN_RATE_PER_M
        + (t_tok / 1_000_000) * THOUGHTS_TOKEN_RATE_PER_M
        + IMAGE_OUTPUT_COST_USD,
        6,
    )


def calc_qa_cost_usd(usage) -> float:
    p_tok = getattr(usage, "prompt_token_count", 0) or 0
    c_tok = getattr(usage, "candidates_token_count", 0) or 0
    t_tok = getattr(usage, "thoughts_token_count", 0) or 0
    return round(
        (p_tok / 1_000_000) * QA_INPUT_RATE_PER_M
        + ((c_tok + t_tok) / 1_000_000) * QA_OUTPUT_RATE_PER_M,
        6,
    )


def build_prompt(job: dict) -> str:
    cat = job["category"]
    if cat == "public_woodcut":
        style = PUBLIC_WOODCUT_STYLE
    elif cat == "anime_ult":
        style = ANIME_ULT_STYLE
    elif cat == "anime_legend":
        style = ANIME_LEGEND_STYLE
    else:
        style = CHAR_COMMON_WOODCUT_STYLE
    return f"{style}\n\n{FRAME_43_INTEGRITY}\n\nCARD ART BRIEF:\n{job['prompt']}"


def run_qa_gate(client: genai.Client, img_bytes: bytes, job: dict) -> tuple[dict, dict]:
    cat = job["category"]
    extra_ref = job.get("extra_ref")
    parts: list = [types.Part.from_bytes(data=img_bytes, mime_type="image/png")]
    ref_instruction = ""
    if cat == "anime_ult" and extra_ref is not None:
        parts.append(types.Part.from_bytes(data=extra_ref.read_bytes(), mime_type=mime_for(extra_ref)))
        ref_instruction = (
            "Image 1 is the generated 4:3 card artwork; Image 2 is the official character reference sheet. "
            "Verify Image 1 matches Image 2 character traits accurately (hair color/style, horns/cat ears/hairpin side, heterochromia left/right eye colors if Gemini, outfit, companion/prop) "
            "AND that Image 1 is a single illustration (NOT a multi-view turnaround sheet)."
        )
    else:
        ref_instruction = "Image 1 is the generated 4:3 card artwork."

    if cat == "public_woodcut":
        qa_text = (
            f"{ref_instruction}\nInspect strictly for card {job['card_id']} ({job['name']}):\n"
            f"Target scene: {job['scene_check']}\n"
            f"Allowed suit object count (cups/wands/coins): [{job['min_phys']}, {job['max_phys']}].\n"
            "Return JSON ONLY with keys:\n"
            '{"physical_suit_count": int, "floating_or_array": bool, "oil_or_van_gogh_swirls": bool, '
            '"cropped_head_or_subject": bool, "has_baked_text_or_border": bool, "scene_match": bool, '
            '"passed": bool, "reason": str}\n'
            "Rules for passed=true: physical_suit_count inside allowed range, floating_or_array=false, "
            "oil_or_van_gogh_swirls=false, cropped_head_or_subject=false (top of head/crown/hat/cup/staff NOT cut off at edge), "
            "has_baked_text_or_border=false, scene_match=true."
        )
    elif cat == "anime_ult":
        qa_text = (
            f"{ref_instruction}\nInspect strictly for ultimate bust {job['card_id']} ({job['name']}):\n"
            f"Requirements: {job['scene_check']}\n"
            "Return JSON ONLY with keys:\n"
            '{"matches_character_sheet": bool, "cropped_head_horns_ears_or_buns": bool, '
            '"copied_reference_layout_collage": bool, "has_baked_text_or_border": bool, '
            '"passed": bool, "reason": str}\n'
            "Rules for passed=true: matches_character_sheet=true, cropped_head_horns_ears_or_buns=false, "
            "copied_reference_layout_collage=false, has_baked_text_or_border=false."
        )
    elif cat == "anime_legend":
        qa_text = (
            f"{ref_instruction}\nInspect strictly for Legend card {job['card_id']} ({job['name']}):\n"
            f"Requirements: {job['scene_check']}\n"
            "Return JSON ONLY with keys:\n"
            '{"luminous_anime_fantasy_style": bool, "still_looks_like_old_1909_print": bool, '
            '"cropped_canopy_banner_or_subject": bool, "has_roman_numeral_or_title_text": bool, '
            '"has_gore": bool, "passed": bool, "reason": str}\n'
            "Rules for passed=true: luminous_anime_fantasy_style=true, still_looks_like_old_1909_print=false, "
            "cropped_canopy_banner_or_subject=false, has_roman_numeral_or_title_text=false, has_gore=false."
        )
    else:  # char_common_woodcut
        qa_text = (
            f"{ref_instruction}\nInspect strictly for character common artifact card {job['card_id']} ({job['name']}):\n"
            f"Requirements: {job['scene_check']}\n"
            "Return JSON ONLY with keys:\n"
            '{"has_human_or_face": bool, "bold_dark_woodcut_style": bool, '
            '"cropped_artifact": bool, "has_baked_text_or_border": bool, '
            '"scene_match": bool, "passed": bool, "reason": str}\n'
            "Rules for passed=true: has_human_or_face=false, bold_dark_woodcut_style=true, "
            "cropped_artifact=false, has_baked_text_or_border=false, scene_match=true."
        )

    resp = client.models.generate_content(
        model=QA_MODEL,
        contents=parts + [qa_text],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    usage = getattr(resp, "usage_metadata", None)
    qa_usage = {
        "prompt_tokens": getattr(usage, "prompt_token_count", 0) or 0,
        "candidates_tokens": getattr(usage, "candidates_token_count", 0) or 0,
        "thoughts_tokens": getattr(usage, "thoughts_token_count", 0) or 0,
        "cost_usd": calc_qa_cost_usd(usage),
    }
    try:
        parsed = json.loads((resp.text or "{}").strip())
    except Exception:
        parsed = {"passed": False, "reason": f"Invalid JSON from QA: {(resp.text or '')[:160]}"}
    return parsed, qa_usage


def main() -> int:
    for k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        os.environ.pop(k, None)

    V5_RAW.mkdir(parents=True, exist_ok=True)
    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)

    # Pre-check all reference paths cleanly before calling API
    for job in JOBS:
        for rp in job["style_refs"]:
            if not rp.is_file():
                raise FileNotFoundError(f"Missing style ref: {rp}")
        if job.get("extra_ref") is not None and not job["extra_ref"].is_file():
            raise FileNotFoundError(f"Missing extra ref: {job['extra_ref']}")

    results: list[dict] = []
    total_gen_calls = 0
    total_qa_calls = 0
    total_429 = 0
    total_gen_cost_usd = 0.0
    total_qa_cost_usd = 0.0

    for idx, job in enumerate(JOBS):
        cid = job["card_id"]
        out_path = V5_RAW / f"v5_raw_{cid}.png"
        if out_path.is_file() and out_path.stat().st_size > 10_000:
            print(f"[{idx+1}/20] SKIP existing {out_path.name}", flush=True)
            results.append({
                "card_id": cid,
                "name": job["name"],
                "category": job["category"],
                "status": "skipped_existing",
                "path": str(out_path),
                "bytes": out_path.stat().st_size,
                "attempts": 0,
                "retries_429": 0,
                "rejected_attempts": 0,
                "failed_attempts": 0,
                "gen_cost_usd": 0.0,
                "qa_cost_usd": 0.0,
            })
            continue

        refs: list[Path] = list(job["style_refs"])
        if job.get("extra_ref") is not None:
            refs.append(job["extra_ref"])
        ref_names = [p.name for p in refs]
        prompt_txt = build_prompt(job)

        print(f"[{idx+1}/20] Generating {cid} ({job['name']}) [{job['category']}] refs={ref_names}", flush=True)
        t0 = time.monotonic()
        retries_429 = 0
        rejected_attempts = 0
        failed_attempts = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        card_gen_cost = 0.0
        card_qa_cost = 0.0
        final_rec: dict | None = None

        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(f"  Attempt {attempt}/{MAX_ATTEMPTS}...", flush=True)
            try:
                content_parts = [
                    types.Part.from_bytes(data=rp.read_bytes(), mime_type=mime_for(rp))
                    for rp in refs
                ] + [prompt_txt]

                total_gen_calls += 1
                resp = client.models.generate_content(
                    model=GEN_MODEL,
                    contents=content_parts,
                    config=types.GenerateContentConfig(
                        response_modalities=["IMAGE"],
                        image_config=types.ImageConfig(
                            aspect_ratio="4:3",
                            image_size="1K",
                            output_mime_type="image/png",
                        ),
                    ),
                )
                img_bytes = extract_image_bytes(resp)
                if not img_bytes:
                    raise RuntimeError("Empty image response from Vertex AI")

                usage = getattr(resp, "usage_metadata", None)
                att_gen_cost = calc_gen_cost_usd(usage)
                card_gen_cost += att_gen_cost
                total_gen_cost_usd += att_gen_cost

                total_qa_calls += 1
                qa, qa_usage = run_qa_gate(client, img_bytes, job)
                card_qa_cost += qa_usage["cost_usd"]
                total_qa_cost_usd += qa_usage["cost_usd"]

                passed = bool(qa.get("passed"))
                att_info = {
                    "attempt": attempt,
                    "refs": ref_names,
                    "bytes": len(img_bytes),
                    "prompt_tokens": getattr(usage, "prompt_token_count", None) if usage else None,
                    "candidates_tokens": getattr(usage, "candidates_token_count", None) if usage else None,
                    "thoughts_tokens": getattr(usage, "thoughts_token_count", None) if usage else None,
                    "total_tokens": getattr(usage, "total_token_count", None) if usage else None,
                    "gen_cost_usd": att_gen_cost,
                    "qa_usage": qa_usage,
                    "qa": qa,
                }
                attempt_logs.append(att_info)
                print(
                    f"  -> Gen OK ({len(img_bytes)} B, ${att_gen_cost:.4f}), QA pass={passed}: {json.dumps(qa, ensure_ascii=False)}",
                    flush=True,
                )

                if passed:
                    out_path.write_bytes(img_bytes)
                    final_rec = {
                        "card_id": cid,
                        "name": job["name"],
                        "category": job["category"],
                        "status": "generated",
                        "path": str(out_path),
                        "bytes": len(img_bytes),
                        "attempts": attempt,
                        "retries_429": retries_429,
                        "rejected_attempts": rejected_attempts,
                        "failed_attempts": failed_attempts,
                        "gen_cost_usd": round(card_gen_cost, 6),
                        "qa_cost_usd": round(card_qa_cost, 6),
                        "errors": errors,
                        "elapsed_s": round(time.monotonic() - t0, 2),
                        "attempt_logs": attempt_logs,
                    }
                    break
                else:
                    rejected_attempts += 1
                    rej_path = V5_RAW / f"{out_path.stem}_rej_attempt{attempt}.png"
                    rej_path.write_bytes(img_bytes)
                    print(f"  -> REJECTED by QA ({rej_path.name}); {'retrying' if attempt < MAX_ATTEMPTS else 'max reached'}", flush=True)
                    if attempt < MAX_ATTEMPTS:
                        time.sleep(2.0)

            except Exception as exc:
                err_str = f"{type(exc).__name__}: {exc}"
                errors.append(err_str[:400])
                failed_attempts += 1
                is_429 = ("429" in err_str) or ("RESOURCE_EXHAUSTED" in err_str)
                print(f"  -> ERR attempt {attempt} ({'429' if is_429 else 'other'}): {err_str[:220]}", flush=True)
                if is_429:
                    retries_429 += 1
                    total_429 += 1
                if attempt < MAX_ATTEMPTS:
                    wait_s = RETRY_WAIT_429_SEC if is_429 else RETRY_WAIT_OTHER_SEC
                    print(f"  -> Sleeping {wait_s}s...", flush=True)
                    time.sleep(wait_s)

        if final_rec is None:
            final_rec = {
                "card_id": cid,
                "name": job["name"],
                "category": job["category"],
                "status": "failed",
                "path": None,
                "bytes": 0,
                "attempts": MAX_ATTEMPTS,
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": failed_attempts,
                "gen_cost_usd": round(card_gen_cost, 6),
                "qa_cost_usd": round(card_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }

        results.append(final_rec)
        # Incremental report flush after each card so partial progress is never lost
        _write_report(
            results=results,
            total_gen_calls=total_gen_calls,
            total_qa_calls=total_qa_calls,
            total_429=total_429,
            total_gen_cost_usd=total_gen_cost_usd,
            total_qa_cost_usd=total_qa_cost_usd,
        )
        if idx < len(JOBS) - 1:
            time.sleep(INTER_CARD_PAUSE_SEC)

    succeeded = sum(1 for r in results if r["status"] in ("generated", "skipped_existing"))
    failed = sum(1 for r in results if r["status"] == "failed")
    total_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)
    print(f"[DONE] Report saved to {REPORT_PATH}", flush=True)
    print(
        f"[SUMMARY] succeeded={succeeded}/20, failed={failed}, gen_calls={total_gen_calls}, qa_calls={total_qa_calls}, 429s={total_429}, total_usd=${total_usd:.4f}",
        flush=True,
    )
    return 1 if failed > 0 else 0


def _write_report(
    *,
    results: list[dict],
    total_gen_calls: int,
    total_qa_calls: int,
    total_429: int,
    total_gen_cost_usd: float,
    total_qa_cost_usd: float,
) -> None:
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "aspect_ratio": "4:3",
        "image_size": "1K",
        "concurrency": 1,
        "retry_wait_429_sec": RETRY_WAIT_429_SEC,
        "max_attempts": MAX_ATTEMPTS,
        "pricing_formula": {
            "gen_image_usd": IMAGE_OUTPUT_COST_USD,
            "gen_input_per_1m_usd": INPUT_TOKEN_RATE_PER_M,
            "gen_thoughts_per_1m_usd": THOUGHTS_TOKEN_RATE_PER_M,
            "qa_input_per_1m_usd": QA_INPUT_RATE_PER_M,
            "qa_output_and_thoughts_per_1m_usd": QA_OUTPUT_RATE_PER_M,
        },
        "cards_requested": len(JOBS),
        "cards_processed_so_far": len(results),
        "cards_succeeded": sum(1 for r in results if r["status"] in ("generated", "skipped_existing")),
        "cards_failed": sum(1 for r in results if r["status"] == "failed"),
        "total_gen_calls": total_gen_calls,
        "total_qa_calls": total_qa_calls,
        "total_429_events": total_429,
        "total_gen_cost_usd": round(total_gen_cost_usd, 6),
        "total_qa_cost_usd": round(total_qa_cost_usd, 6),
        "total_cost_usd": round(total_gen_cost_usd + total_qa_cost_usd, 6),
        "results": results,
    }
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
