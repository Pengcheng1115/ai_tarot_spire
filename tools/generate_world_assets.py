#!/usr/bin/env python3
"""
Unified Vertex AI Generator for 111 World & UI Assets (AI Tarot Spire).
Runs in gemini_surf_buddy .venv python (uses google.genai).

Batches:
- A  (4,  16:9 -> 1280x720 WebP): act1_arena, act2_arena, act3_arena, star_chart_bg
- A2 (2,  3:4  -> 360x480  WebP): fate_card_back, fate_card_front
- A3 (73, 1:1  -> 256x256 RGBA WebP): 13 map nodes + 40 relics + 20 runes (pure #FFFFFF bg)
- D  (32, 4:3  -> 640x480  WebP): 32 event illustrations loaded dynamically from data/events.json

Hard rules enforced:
- Concurrency = 1 (strictly sequential)
- 429 rate-limit exponential backoff [30, 60, 90, 120, 120, 120]s (NEVER counts against QA retries)
- Max 3 generated-image QA attempts per asset
- Hard budget cap $14.00 tracked persistently in 美术母版/全美术补齐_v4/world_assets_report.json
- Before every image-gen call: if spent_usd + 0.09 > 14.00 -> immediate stop
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

for _k in ("GOOGLE_CLOUD_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
    os.environ.pop(_k, None)

from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
DATA_DIR = ROOT / "data"
V5_43_RAW = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试" / "raw_v5_43"
SW3_REF = V5_43_RAW / "v5_43_sword_03.png"
SW6_REF = V5_43_RAW / "v5_43_sword_06.png"
CHAR_REF_DIR = ROOT / "美术母版" / "标准人设参考" / "upload_lite"

OUT_DIR = ROOT / "美术母版" / "全美术补齐_v4"
RAW_DIR = OUT_DIR / "raw"
REJECTED_DIR = OUT_DIR / "rejected"
REPORT_PATH = OUT_DIR / "world_assets_report.json"

PROJECT_ID = "gen-lang-client-0965932809"
LOCATION = "global"
GEN_MODEL = "gemini-nano-banana-2.1"
QA_MODEL = "gemini-3-flash-preview"

BUDGET_CAP_USD = 14.00
PRECALL_BUFFER_USD = 0.09
BACKOFF_429_SCHEDULE = [30, 60, 90, 120, 120, 120]
RETRY_WAIT_OTHER_SEC = 8
MAX_QA_ATTEMPTS = 3
MAX_NON429_ERRORS = 3
INTER_CALL_PAUSE_SEC = 1.5

IMAGE_OUTPUT_COST_USD = 0.0672
INPUT_TOKEN_RATE_PER_M = 0.50
THOUGHTS_TOKEN_RATE_PER_M = 3.00
QA_INPUT_RATE_PER_M = 0.50
QA_OUTPUT_RATE_PER_M = 3.00

CHAR_REFS: dict[str, Path] = {
    "chatgpt": CHAR_REF_DIR / "ref_gpt.jpg",
    "claude": CHAR_REF_DIR / "ref_claude.jpg",
    "deepseek": CHAR_REF_DIR / "ref_deepseek_mini.jpg",
    "gemini": CHAR_REF_DIR / "ref_gemini.jpg",
    "glm": CHAR_REF_DIR / "ref_glm.jpg",
    "grok": CHAR_REF_DIR / "ref_grok.jpg",
    "kimi": CHAR_REF_DIR / "ref_kimi.jpg",
    "qwen": CHAR_REF_DIR / "ref_qwen.jpg",
}

CHAR_TRAITS: dict[str, str] = {
    "chatgpt": (
        "silver-white wavy hair with top ahoge, lilac eyes, pointed elf ears, TWO curved white dragon horns, "
        "white Chinese-knot tassel hairpin on her left side, white high-collar sleeveless Chinese gown with detached sheer sleeves, "
        "translucent ivory dragon wings behind shoulders"
    ),
    "claude": (
        "long wavy warm copper-orange hair, gentle amber-gold eyes, orange sunburst-daisy floral hairclip with black-and-white ribbons on her left side, "
        "crisp white ruffled Victorian high-collar blouse, black ribbon cravat, orange sunburst collar brooch, dark-brown tailored corset & long skirt"
    ),
    "deepseek": (
        "compact cute 3-head-tall chibi whale-maid girl with cobalt-to-cyan wavy hair, curved top ahoge strand, sparkling sapphire eyes, "
        "twin dark-navy whale-fin ears with cyan ribbon bow, crisp white ruffled maid headband, dark-navy collared maid dress with white ruffled bib apron "
        "showing navy spouting-whale emblem, dark-navy forked whale tail curving behind"
    ),
    "gemini": (
        "blue-violet-to-rose-pink gradient wavy hair with twin high space buns and top ahoge, furry dark-indigo cat ears (pink inside), "
        "4-point iridescent star clip on her left side, strict heterochromia (magenta-pink right eye on viewer's left, amber-gold left eye on viewer's right), "
        "navy-violet star-trimmed dress and curving cat tail"
    ),
    "glm": (
        "long straight jet-black hair, cool slate eyes, black-and-white fox/wolf ears flanking a black-and-white frilled maid headband with pushed-up sleeping eye-mask on top, "
        "white-and-black 'Z' emblem bow with twin silver bells, poised black-and-white Gothic Victorian academy dress"
    ),
    "grok": (
        "golden-blonde voluminous twin-tails tied with black bows and bat-wing hairclips, curved ahoge, tiny black-gold ring-slash crown-tiara, "
        "pointed elf ears, sapphire-blue eyes, confident fang smirk, red-collared black gothic dress, small dark bat wings, double-headed black-gold battleaxe nearby"
    ),
    "kimi": (
        "long flowing silver-white wavy hair with soft ice-blue inner streaks, pale lavender-grey eyes, crisp white ruffled headband with silver crescent-moon prism clip "
        "and dark navy 'K' bow on her left side, white ruffled collar with dark bow, deep navy starry music-score mantle dress"
    ),
    "qwen": (
        "soft periwinkle-lavender wavy hair with woven side braid over her left shoulder, bright violet eyes, dark-navy and white beret cap with 3-petal swirl emblem on her right side, "
        "white-and-cobalt Chinese dress with dark-navy gold-trimmed shawl, holding an ornate blue-and-gold folding fan"
    ),
}

WOODCUT_ARENA_STYLE = (
    "STYLE LOCK TO ATTACHED WOODCUT REFERENCE CARDS (Sword 3 & Sword 6): "
    "Dark gothic-tarot woodcut environment illustration (16:9 widescreen full-bleed) with bold #090a10 carved ink outlines, "
    "crisp straight directional line hatching, 3-tone flat cel shading, deep obsidian-emerald (#090a10 to #121c1a) shadows, "
    "and restrained antique forged-brass (#d6b267 / #f2d590) architectural accents. "
    "STRICTLY NO oil-paint blur, NO Van Gogh sky swirls, NO 3D glossy plastic lighting. "
    "STAGE READABILITY (CRITICAL): Keep the central and lower-center floor flat, dark, quiet, and completely unobstructed "
    "(so game character/monster sprites and bottom sunken cards read effortlessly!). "
    "ZERO people, ZERO monsters, ZERO UI elements, ZERO text, ZERO Roman numerals, ZERO outer frames or borders."
)

BATCH_A_SPECS: list[dict] = [
    {
        "id": "act1_arena",
        "batch": "A",
        "aspect": "16:9",
        "title": "Act 1 战场背景：暮色教堂废墟与碎星仪石阶",
        "use_sw_refs": True,
        "brief": (
            "Twilight Gothic cathedral ruins & shattered brass astrolabe floor under pale nocturnal obsidian-emerald mist (#090a10..#121c1a). "
            "Crumbling Gothic pointed stone arches, fractured lancet stained-glass ruins, and ancient weathered columns frame ONLY the distant background and outer left/right edges. "
            "Across the entire center and lower-center foreground opens a broad, quiet, flat dark obsidian slate flagstone terrace inlaid with subtle tarnished forged-brass (#d6b267) astrolabe arcs. "
            "Cool twilight indigo-emerald mist lingers softly along the distant archway arches; keep center stage calm, dark, flat, and unobstructed."
        ),
    },
    {
        "id": "act2_arena",
        "batch": "A",
        "aspect": "16:9",
        "title": "Act 2 战场背景：黑曜螺旋钟楼桥与余烬铜拱",
        "use_sw_refs": True,
        "brief": (
            "Obsidian spiral clockwork spire bridge & ember-lit forged-brass Gothic arches beneath brooding deep-indigo storm clouds (#090a10..#121c1a). "
            "Massive dark carved stone gears, riveted iron buttresses, and distant warm ember-orange furnace braziers line ONLY the far background parapet and outer tower flanks. "
            "Across the entire center and lower-center opens a wide, flat, unobstructed dark basalt & tarnished brass bridge floor inlaid with subtle interlocking astrolabe circles. "
            "Straight ink wind hatching in the upper storm sky; keep center battle floor quiet, dark, and clean."
        ),
    },
    {
        "id": "act3_arena",
        "batch": "A",
        "aspect": "16:9",
        "title": "Act 3 战场背景：碎星穹顶圣殿与浑天铜环",
        "use_sw_refs": True,
        "brief": (
            "Apex astral sanctum of fractured stained-glass cosmos & ancient suspended forged-brass astrolabe rings (#090a10..#121c1a). "
            "High overhead in the deep starry midnight void hang towering broken antique-brass armillary rings and shattered celestial rose-window arches along the distant perimeter. "
            "Below across the entire center and lower-center stretches a calm, flat, dark obsidian-emerald marble sanctum floor etched with faint golden-teal star-ring geometry. "
            "Serene luminous cosmic depth above, quiet flat unobstructed dark stage floor below."
        ),
    },
    {
        "id": "star_chart_bg",
        "batch": "A",
        "aspect": "16:9",
        "title": "星图底板：黑曜翡翠古铜星盘羊皮纸桌台",
        "use_sw_refs": True,
        "brief": (
            "Top-down flat dark obsidian-emerald (#090a10 to #121c1a) nocturnal star-chart tabletop & weathered midnight-indigo parchment backdrop for a game world map UI. "
            "Across the deep moody slate-emerald surface run very faint, low-contrast engraved antique forged-brass (#d6b267 at muted 25% opacity) concentric compass circles, "
            "thin rhumb lines, subtle corner astrolabe dial arcs, and delicate straight ink parchment hatching with dark vignette edges. "
            "CRITICAL USABILITY: Keep the entire surface dark, low-contrast, calm, and uncluttered so bright map nodes and glowing paths placed on top stand out sharply! "
            "STRICTLY ZERO written text, ZERO letters, ZERO Roman numerals, ZERO pinned icons, ZERO characters."
        ),
    },
]

FATE_CARD_STYLE = (
    "STYLE LOCK TO ATTACHED WOODCUT REFERENCE CARDS (Sword 3 & Sword 6): "
    "3:4 vertical dark gothic-tarot card illustration in deep obsidian-emerald (#090a10..#121c1a), "
    "bold carved black ink outlines, crisp straight ink hatching, and ornate antique forged-brass (#d6b267 / #f2d590) Art Nouveau / gothic filigree. "
    "STRICTLY ZERO text, ZERO letters, ZERO words, ZERO Roman numerals, ZERO numbers."
)

BATCH_A2_SPECS: list[dict] = [
    {
        "id": "fate_card_back",
        "batch": "A2",
        "aspect": "3:4",
        "title": "命运翻牌背面：黑曜金银丝占卜牌背",
        "use_sw_refs": True,
        "brief": (
            "Symmetrical ornate obsidian & forged-brass filigree Tarot card back design filling the 3:4 vertical card cleanly with thin dark margin. "
            "Double hairline antique forged-brass geometric gothic border enclosing symmetrical crescent moons top and bottom, "
            "an all-seeing celestial brass eye & eight-pointed radiant compass star at the exact center over dark obsidian-emerald starlight hatching, "
            "delicate pomegranate and laurel filigree corners. Clean symmetrical vector-engraved ink precision. ZERO text, ZERO numerals."
        ),
    },
    {
        "id": "fate_card_front",
        "batch": "A2",
        "aspect": "3:4",
        "title": "命运翻牌正面：秘仪星镜神谕卡面",
        "use_sw_refs": True,
        "brief": (
            "Mystical dark gothic-tarot Oracle Mirror & Veil medallion card front waiting to display prophecy text in center UI overlay. "
            "Ornate antique forged-brass gothic archway and parted deep-indigo pomegranate velvet curtains framing an oval dark mirror medallion "
            "filled with calm deep obsidian-teal twilight mist and subtle glowing brass star-compass corners. "
            "Keep the inner mirror center dark, calm, and uncluttered for clean UI badge readability! ZERO text, ZERO letters, ZERO Roman numerals."
        ),
    },
]

ICON_STYLE_LOCK = (
    "DARK GOTHIC-TAROT WOODCUT GAME ICON / EMBLEM (2D VECTOR-ENGRAVED SPRITE): "
    "Single cohesive, bold, crisp dark gothic-tarot carved ink emblem matching deep obsidian-emerald (#090a10..#121c1a), "
    "forged antique brass (#d6b267 / #f2d590), muted slate, and jewel-toned arcane highlights, "
    "drawn with thick confident #090a10 black outer ink contours and crisp woodcut cross-hatching + clean 3-tone cel shading. "
    "SILHOUETTE SEALING REQUIREMENT (CRITICAL): Every single outer edge of the emblem MUST be enclosed by a solid thick #090a10 dark ink outline "
    "(NEVER leave bright silver/gold/white highlights bleeding open into the backdrop; shade bright metal or crystal in warm parchment #bfb39b, silver-slate #8d959e, or jewel tints — NEVER pure #FFFFFF!). "
    "COMPOSITION & ISOLATION (STRICTLY MANDATORY): "
    "Centered cleanly inside the 1:1 square with generous 12% pure white empty margin on ALL 4 edges (top, bottom, left, right — ZERO clipped spikes/tips!). "
    "Sitting on a 100% uniform flat solid #FFFFFF pure white studio background ONLY — "
    "ZERO cast floor shadow, ZERO ground plane, ZERO dark square box behind it, ZERO vignette, "
    "ZERO detached floating dust/sparks/stars separated from the emblem, ZERO text, ZERO letters, ZERO Roman numerals."
)

RARITY_ACCENTS = {
    "common": "aged tarnished bronze (#b59259), muted pewter silver (#8d959e), warm dark slate shadows (#182022)",
    "uncommon": "dark oxidized brass (#c8a85e) inlaid with luminous abyss-teal & moonlight emerald (#63d8cb / #7cd4ef) arcane sheen",
    "rare": "rich burnished antique gold (#f2d590) inlaid with vibrant ruby-crimson (#d9534f) jewel fire & obsidian engraving",
    "shop": "forged merchant gold (#d6b267) inlaid with mystical royal amethyst-violet (#a78bfa) gemstone glow & deep velvet obsidian",
    "boss": "cursed obsidian iron (#111518) veined with blazing molten dark-gold & ember-orange (#f59e0b / #ef6c35) furnace glow",
}

MAP_NODE_SPECS: list[tuple[str, str, str]] = [
    ("node_fight", "普通战斗节点", "Crossed spectral steel-cyan twin swords mounted solidly in front of a notched dark obsidian-and-brass heraldic shield medallion, joined as one unified emblem"),
    ("node_elite", "精英战斗节点", "Fierce horned obsidian-iron & crimson-crested gothic warhelm medallion with forged-brass brow rivets and deep ruby eye-slits"),
    ("node_boss_1", "Act 1 Boss 逆位死神", "Grim aged-parchment skull crowned in dark iron hood crossed cleanly behind by a curved obsidian-iron scythe and brass hourglass joined into one cohesive crest"),
    ("node_boss_2", "Act 2 Boss 逆位高塔", "Cracked jagged dark-obsidian gothic fortress tower spire glowing with blazing ember-orange furnace fissures inside, topped by a crooked forged-brass crown"),
    ("node_boss_3", "Act 3 Boss 逆位世界", "Majestic obsidian & burnished forged-brass celestial armillary sphere medallion flanked closely by sweeping carved metallic wings tucked symmetrically inside margins"),
    ("node_mystery", "？ 神秘帷幕节点", "Symmetrical draped dark slate-violet gothic veil archway cradling a single forged-brass lantern glowing with an abyss-teal all-seeing third-eye jewel"),
    ("node_campfire", "IX 隐者篝火节点", "Wrought-iron hanging hermit lantern suspended tightly from an iron tripod rack directly above crackling warm amber-orange campfire flames and charred logs"),
    ("node_shop", "III 皇后星尘商店", "Ornate forged-brass merchant balance scales resting solidly atop an emerald-teal velvet gem pouch bound with braided gold cord"),
    ("node_sun", "XIX 太阳宝箱节点", "Heavy ornate obsidian & forged-brass treasure coffret chest slightly ajar with warm golden solar radiance glowing along its carved sun-disc clasp"),
    ("node_temperance", "XIV 节制净化节点", "Two tilted engraved pewter-silver and forged-brass chalices linked seamlessly by a single solid ink-outlined arc of luminous abyss-teal water"),
    ("node_judgment", "XX 审判觉醒节点", "Heraldic winged forged-brass awakening trumpet draped with a dark banner bearing a crisp four-pointed brass star emblem, wings tucked compactly"),
    ("node_hanged", "XII 倒吊人献祭节点", "Inverted carved obsidian-and-brass Celtic rune knot suspended firmly within a tarnished forged-brass crescent halo ring"),
    ("node_altar", "V 教皇祭坛节点", "Two crossed ornate forged-brass cathedral keys resting firmly atop a carved dark onyx gothic shrine altar block"),
]

RELIC_ENGLISH_SHAPES: dict[str, str] = {
    "relic_silver_moon": "crescent moon arc cradling three hollow pierced small stars inside one cohesive half-ring bronze-and-silver emblem",
    "relic_ember": "oval forged-bronze badge with jagged smoldering charcoal-ember notched edges and glowing fissure lines",
    "relic_sword_spine": "slender vertical sword-spine central blade axis flanked symmetrically by carved metallic feathered wings (winged sword silhouette, no circular frame)",
    "relic_scales": "symmetrical hanging twin-pan balance scales bronze emblem with a sharp pointed spire rising from the center crossbar (pure balance-scales silhouette, no enclosing ring)",
    "relic_wind_feather": "angled swept metallic quill-feather brooch carved with three crisp trailing wind-streak notches at its tail tip (pure feather silhouette, no circular ring)",
    "relic_stone_shield": "thick-rimmed flat-top tapering octagonal tower-shield bronze & dark basalt crest",
    "relic_whetstone_edge": "irregular polygonal bronze-and-slate emblem joining a triangular whetstone wedge with a diagonal honed blade edge",
    "relic_mist_bell": "hanging forged-bronze ritual bell emblem with twin top suspension ear-loops and wave-notched lower rim (pure bell silhouette, no circle frame)",
    "relic_coin_pouch": "tied-neck plump coin pouch emblem bound at top with a four-point cross-star ribbon knot (pure pouch silhouette)",
    "relic_tide_conch": "spiral conch shell cross-section emblem curling gracefully to the right with incised oceanic ridges",
    "relic_verdict_seal": "regular hexagonal pierced bronze frame housing an inner cross-star precision reticle joined solidly to all six edges",
    "relic_torch_crown": "jagged forged-bronze crown silhouette emblem topped with three sculpted flame-tongues converging upward (pure crown silhouette, no ring)",
    "relic_blood_thorn": "circular ring emblem of two intertwined briar-thorn strands sprouting sharp outward thorns with dark crimson sheen",
    "relic_ash_seal": "square weathered stone-and-bronze stele tablet with one upper corner cracked and chipped diagonally away",
    "relic_quill_scroll": "vertical rectangular forged-bronze scroll tablet with its bottom-left corner folded crisply upward into a triangular dog-ear crease",
    "relic_star_reaper": "crescent sickle blade emblem with short hooked grip and sharp four-pointed star finial tips (pure sickle silhouette, no ring)",
    "relic_veil_seal": "arched gothic curtain-veil emblem hung with sculpted pomegranate tassels and glowing teal trim",
    "relic_divination_compass": "notched circular bronze compass dial inset with an eight-pointed star pointer needle",
    "relic_twin_seal": "joined twin-faced crescent-moon & star half-disc emblem sitting back-to-back in symmetrical harmony",
    "relic_hourglass_seal": "slender pinched-waist hourglass frame emblem holding symmetrical glowing stardust sand top and bottom (pure hourglass silhouette)",
    "relic_wax_seal": "irregular melted wax-seal bronze stamp with organic dripped edges stamped cleanly with a glowing five-pointed star emblem",
    "relic_bridge_star": "pierced triangular bronze wind-chime emblem suspending four slender blade chimes firmly by brass rings",
    "relic_chant_candle": "tall slender candlestick emblem on a round tray dish with spiral carved wax drips and steady glowing flame (pure candlestick silhouette)",
    "relic_empty_cup": "fan-shaped spiral nautilus shell emblem engraved with glowing concentric water-wave ripples",
    "relic_verdict_bell": "hexagonal forged-bronze ritual chime bell emblem crowned with a crisp cross-shaped hanging loop (pure bell silhouette)",
    "relic_obsidian_thorn": "diamond-shaped dark obsidian & bronze emblem bristling with eight outward-pointing hooked barbs",
    "relic_stardust_pouch": "gathered cloth stardust pouch relief emblem fastened with a glowing pentagram brass clasp",
    "relic_bead_string": "slender-necked round-bellied alchemical phial bottle emblem sealed at the mouth with a double-looped cord knot (pure bottle silhouette)",
    "relic_full_chalice": "wide-mouthed footed ceremonial chalice emblem overflowing along the rim with three sculpted luminous wave crests",
    "relic_star_ring": "pierced double-orbiting interlocking rings emblem studded with ten gleaming star rivets",
    "relic_astrolabe_four": "spherical armillary astrolabe emblem of four intersecting ecliptic brass rings cradling a glowing central star",
    "relic_starforge_anvil": "inverted-trapezoid heavy star-iron blacksmith anvil emblem etched with hammer scars and glowing forge fissures (pure anvil silhouette)",
    "relic_empty_mirror": "hollow-centered circular mirror frame emblem engraved around its wide rim with alternating clockwise and counterclockwise arrows",
    "relic_solar_corona": "fierce solar corona emblem radiating twelve sharp pointed sun-blades outward in gilded bronze and crimson fire",
    "relic_empress_mirror": "ornate oval handheld mirror emblem with a slender thorny rose-vine handle and violet-brass filigree (pure hand-mirror silhouette)",
    "relic_four_winds_compass": "cross-shaped four-winds astrolabe emblem with four outward arrowhead pointers around a pierced circular center",
    "relic_chain_pendulum": "elongated faceted diamond plumb-bob pendulum emblem with a top suspension ring and sharp hexagonal spire tip (pure pendulum silhouette)",
    "relic_world_axis": "vertical ornate spear-axis scepter piercing straight through twin concentric orbital rings in molten dark gold & ember",
    "relic_reversed_crown": "inverted three-pronged tyrannical crown emblem pointing sharp tines downward with molten gold & ember fissures (pure inverted crown silhouette)",
    "relic_fool_boots": "pointed traveler's ankle boot emblem with sculpted feathered wings sprouting cleanly from the heel (pure winged boot silhouette, no ring)",
}

RUNE_VISUAL_SPECS: dict[str, tuple[str, str]] = {
    "rune_reverse_hourglass": ("octagonal dark obsidian stone tablet with bevelled bronze rim", "glowing cyan-and-gold inverted hourglass arcane sigil with upward sand stream carved cleanly into center"),
    "rune_star_prism": ("faceted hexagonal dark obsidian crystal tablet", "radiant fractured indigo-cyan prism star sigil splitting twin crisp light beams carved inside stone"),
    "rune_sealing_amber": ("cushion-cut dark amber-rimmed obsidian stone tablet", "glowing amber-gold faceted seal sigil binding crossed dark iron chains carved inside stone"),
    "rune_wax_sword": ("crimson-maroon carved wax-and-obsidian octagonal seal tablet", "crisp glowing steel-cyan upright double-edged sword sigil stamped at center"),
    "rune_wax_cup": ("crimson-maroon carved wax-and-obsidian octagonal seal tablet", "crisp glowing abyss-teal chalice goblet sigil stamped at center"),
    "rune_wax_wand": ("crimson-maroon carved wax-and-obsidian octagonal seal tablet", "crisp glowing ember-orange flaming wand staff sigil stamped at center"),
    "rune_wax_coin": ("crimson-maroon carved wax-and-obsidian octagonal seal tablet", "crisp glowing forged-brass pentacle coin sigil stamped at center"),
    "rune_starlight_dew": ("teardrop-shaped dark obsidian & brass bezel rune tablet", "luminous sapphire-gold four-pointed star cradled inside a glowing liquid dewdrop sigil"),
    "rune_spring_stone": ("rounded diamond dark sea-slate obsidian tablet", "surging luminous aqua-teal triple-wave fountain spiral sigil carved deeply into center"),
    "rune_purify_incense": ("tall gothic-arch obsidian stone tablet with brass border", "engraved golden-teal purification censer emitting a single crisp symmetrical sacred spiral plume"),
    "rune_veil_peek": ("pointed diamond obsidian & violet-brass rune tablet", "parting carved veil sigil revealing a luminous violet-gold clairvoyant third eye at center"),
    "rune_iron_meteor": ("heavy jagged-octagonal dark meteorite-iron tablet", "gleaming silver-cyan tower-shield bastion sigil carved cleanly with riveted bronze rim"),
    "rune_ember_firestone": ("cracked volcanic obsidian octagonal rune tablet", "fierce blazing orange-crimson single flame-spear sigil radiating from center fissure"),
    "rune_meteor_shard": ("asymmetrical faceted dark obsidian crystal shard tablet", "sweeping crimson-amber multi-flare meteor arc sigil etched sharply across face"),
    "rune_vita_nectar": ("oval dark emerald-obsidian cameo tablet with brass bezel", "verdant emerald-gold vital chalice leaf & heart-drop nectar sigil"),
    "rune_sharp_quartz": ("sharp diamond-cut smoky quartz & obsidian tablet", "razor-keen pale-cyan crossed sword-spark sharpness sigil"),
    "rune_bastion_jade": ("thick square-bevelled dark jade-obsidian fortress tablet", "unbreakable emerald-jade castle battlement & shield bastion sigil"),
    "rune_twilight_opal": ("curved marquise-diamond dark opalescent obsidian tablet", "dusky violet-and-amber eclipsed crescent moon & snapped shackle sigil"),
    "rune_coin_string": ("dark slate-gold rectangular-bevelled obsidian tablet", "three linked glowing forged-brass pentacle coins threaded vertically on a carved cord sigil"),
    "rune_ash_crystal": ("smoky ash-grey octagonal obsidian crystal tablet", "ascending pale-violet ash-phoenix feather & twin card-burn sigil"),
}

EVENT_SCENE_EXTRAS: dict[str, str] = {
    "evt_seeker": "A cloaked dust-worn traveler across a small obsidian divination table inside a dim stone corridor hung with deep pomegranate-patterned velvet curtains, sliding a weathered gold-edged deck of parchment tarot cards beside flickering candles and a warm teacup.",
    "evt_starlight_basin": "A serene shallow carved obsidian basin etched with zodiac star tracks gleaming beneath a pomegranate-draped nocturnal shrine archway, filled with still silver-mirror water reflecting an upright astrolabe star pattern overhead.",
    "evt_wandering_scribe": "An elderly bespectacled tarot archivist seated beside a flickering green-shaded brass oil lamp at a narrow wooden scriptorium desk, delicately repairing curled tarot card corners with a fine quill nib, gold-leaf inkpot, and rosewood card drawers.",
    "evt_brass_astrologer": "A quiet brass-smith's low obsidian workbench illuminated by warm brazier embers, displaying vernier calipers, fine chasing files, and several newly forged dark-gold bronze relic medallions lined along a velvet tray.",
    "evt_reversed_altar": "An inverted cracked obsidian sacrificial altar split down the middle by a jagged violet-crimson fissure like bared teeth, with several eerie gleaming star-tinted relic medallions trembling along the glowing rift.",
    "evt_hollow_treasury": "A verdigris-rusted bronze strongbox pressing down one tilted pan of a colossal antique obsidian-and-brass balance scale in a shadowy vault, glittering stardust and rare gold-edged tarot card corners spilling from its cracked lid against heavy iron counterweights.",
    "evt_inverted_hourglass": "A tall ornate obsidian-and-brass framed hourglass hovering mid-air as luminous violet-gold stardust flows upward from the bottom bulb into the top, flanked by translucent drifting echoes of old tarot cards.",
    "evt_cameo_gemini": "Sitting playfully atop an obsidian balustrade beside hanging pomegranate curtains, tossing two gleaming wind-etched star badges lightly between her fingers while holding a lively spare tarot deck under starlit dusk.",
    "evt_cameo_deepseek": "At an obsidian staircase landing beside a miniature celadon porcelain tea set, tiptoeing to carefully pour steaming starlight tea into a cup on a wooden tray with gentle glowing mist droplets and her small whale tail swaying.",
    "evt_cameo_claude": "Beside a warm ornate brass hearth-brazier inside a dim Gothic study, resting a thick hardcover tome on her knee with a neatly clipped bookmark while offering space by the steady amber firelight.",
    "evt_cameo_grok": "Leaning lazily against a dark carved obsidian pillar beside flickering crimson candles with her heavy black-gold battleaxe resting by her boots, black-red skirt trailing the steps while twirling a scorched dark-crimson parchment contract.",
    "evt_cameo_qwen": "Standing beside a gilded bronze Wheel of Fortune astrolabe mechanism etched with pentacle coins at a shadowed stone crossroads, tapping the gear axle delicately with her ornate blue-and-gold folding fan.",
    "evt_act1_unclosed_ledger": "A yellowed parchment will lying open with still-wet dark ink on a moss-touched stone corner table in ruined twilight abbey arches, a faint translucent ghost archivist leaning sorrowfully over the final unfinished line beside a paperweight.",
    "evt_act1_withered_spring": "A silent ancient spring framed by gnarled black branches and mossy stones whose surface lies like a motionless bronze mirror reflecting inverted star rings overhead, faint glowing rune stones half-buried in shallow clear silt.",
    "evt_act1_dusty_tarot_stall": "A deserted wooden fortune-teller's stall draped in faded midnight-blue star-patterned velvet at the edge of dense twilight fog, holding a handwritten parchment note, tarnished bronze coin-charm, and crisp gold-edged cards under a brass paperweight.",
    "evt_act1_scavenger_bell": "A towering tilted Gothic bell tower housing a massive silent clapperless bronze funeral bell wrapped in thorny shadow vines, golden stardust flecks and a dark relic medallion lodged visibly along its high rim.",
    "evt_act2_leaning_spire": "A dizzying fractured spiral stone staircase jutting half-embedded out of an obsidian clockwork spire high in howling indigo storm winds, revealing a soot-darkened warm lantern-lit supply alcove carved at the top landing.",
    "evt_act2_suspended_brazier": "A long vaulted tower gallery where a dozen ornate bronze braziers hover frozen three feet mid-air, suspending motionless blue-and-amber flames above dark flagstones as though time halted mid-collapse.",
    "evt_act2_cracked_scaffold": "Groaning cracked stone-and-timber scaffolding bracing a fractured clockwork tower arch, pinning a gleaming star-iron treasure chest and inlaid bronze medallion tightly beneath a heavy tilted stone lintel.",
    "evt_act2_sealed_ember": "An unfinished cracked dark stone tower-guardian statue encased inside a translucent obsidian bell-jar dome filled with swirling volatile crimson-orange embers and gleaming gold reliquary treasure.",
    "evt_act3_unfinished_circle": "An immense golden astrolabe ring inlaid into dark cosmic sanctum marble with one agonizingly thin arc left incomplete in the northwest corner, radiant floating relics hovering over its hollow center.",
    "evt_act3_echo_corridor": "A grand astral hall lined with tall hexagonal dark crystal pillars reflecting golden spectral echoes of battles past, twin luminous rune stones resting neatly at a pillar plinth.",
    "evt_act3_zero_milestone": "A weathered towering boundary monolith standing alone against high-altitude astral winds, etched deeply with weathered bronze filigree patterns and hiding a gleaming secret stone drawer at its plinth base.",
    "evt_act3_looping_hourglass": "A monumental inverted brass-and-obsidian hourglass suspended beneath shattered stained-glass cosmic arches, violently drawing fallen golden sand streams back upward into an endless glowing loop.",
    "evt_main_gemini": "Standing inside an atmospheric silver-framed twin mirror corridor, tilting her head playfully while lightly clicking twin cyan wind-blades together amidst flickering pink-and-cyan mirror reflections.",
    "evt_main_glm": "Standing composed beside a tall suspended antique brass judicial balance scale in an abandoned obsidian tribunal hall, holding neatly bound leather folios stamped with crisp 'Z' seals.",
    "evt_main_kimi": "Standing gracefully barefoot on calm ankle-deep midnight tidal water under a giant luminous silver full moon rising through bay mist, cradling a silver chalice brimming with glowing moonlight.",
    "evt_main_deepseek": "Perched cheerfully on the moss-edged stone rim of a clear star-reflecting desert well under an endless night sky, cradling a single luminous glowing water droplet in both small hands.",
    "evt_main_chatgpt": "Standing poised behind a wide black-walnut magus altar table inside pomegranate curtains on which rest a steel sword, bronze chalice, lit wooden wand, and forged-brass pentacle coin, with her cute sky-blue cloud puff spirit floating faithfully beside her.",
    "evt_main_claude": "Seated gently beside a warm crackling brass hearth-flame inside a dark library alcove, holding an open hardcover book on her knee while one gentle outstretched hand calms a swirling crimson-gold flame orb.",
    "evt_main_grok": "Leaning confidently in flickering dark-red candlelight with her giant battleaxe slung casually over one shoulder, twirling a gleaming chain of gold coins and dark crimson contract scrolls.",
    "evt_main_qwen": "Standing beside a large ornate golden Wheel of Fortune astrolabe disc engraved with pentacle gears in a starlit chamber, gently fanning the turning spokes with her ornate folding fan.",
}


class RateLimitPauseError(RuntimeError):
    """Raised when >6 consecutive 429 events occur on a single request."""


def is_429_error(exc: Exception) -> bool:
    s = f"{type(exc).__name__}: {exc}"
    return ("429" in s) or ("RESOURCE_EXHAUSTED" in s)


def mime_for(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".webp":
        return "image/webp"
    return "image/png"


def extract_final_image_bytes(resp) -> bytes:
    candidates = getattr(resp, "candidates", None) or []
    if not candidates:
        raise RuntimeError("Empty candidates in response")
    parts = getattr(candidates[0].content, "parts", None) or []
    chosen = None
    for p in parts:
        if getattr(p, "thought", False):
            continue
        inline = getattr(p, "inline_data", None)
        if inline and getattr(inline, "data", None):
            chosen = inline.data
    if chosen is None:
        raise RuntimeError("No non-thought inline image found in response")
    if isinstance(chosen, (bytes, bytearray)):
        return bytes(chosen)
    if isinstance(chosen, str):
        return base64.b64decode(chosen)
    raise TypeError(f"Unsupported inline_data type: {type(chosen)}")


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


def call_with_429_backoff(fn, label: str, on_429) -> object:
    consec_429 = 0
    while True:
        try:
            return fn()
        except Exception as exc:
            if not is_429_error(exc):
                raise
            on_429(exc)
            if consec_429 >= len(BACKOFF_429_SCHEDULE):
                raise RateLimitPauseError(
                    f"{label}: >{len(BACKOFF_429_SCHEDULE)} consecutive 429 RESOURCE_EXHAUSTED; pausing cleanly."
                ) from exc
            wait_s = BACKOFF_429_SCHEDULE[consec_429]
            consec_429 += 1
            print(f"  -> 429 #{consec_429} on {label}, sleeping {wait_s}s (not counting QA retry)...", flush=True)
            time.sleep(wait_s)


def build_all_specs() -> list[dict]:
    specs: list[dict] = []
    specs.extend(BATCH_A_SPECS)
    specs.extend(BATCH_A2_SPECS)

    # Batch A3-1: 13 Map Node Medallions
    for nid, title, desc in MAP_NODE_SPECS:
        specs.append({
            "id": nid,
            "batch": "A3",
            "subgroup": "map_node",
            "aspect": "1:1",
            "title": title,
            "use_sw_refs": False,
            "brief": (
                f"Map node crest medallion ({nid} — {title}): {desc}. "
                "Palette: dark obsidian-emerald (#090a10..#121c1a), antique forged brass (#d6b267 / #f2d590), crisp jewel highlights."
            ),
        })

    # Batch A3-2: 40 Relics from data/relics.json
    relics = json.loads((DATA_DIR / "relics.json").read_text(encoding="utf-8"))
    for r in relics:
        rid = r["id"]
        rarity = r["rarity"]
        rname = r["name"]
        rshape_cn = r["shape"]
        rtext_cn = r["text"]
        rshape_en = RELIC_ENGLISH_SHAPES.get(rid, rshape_cn)
        accent = RARITY_ACCENTS[rarity]
        specs.append({
            "id": rid,
            "batch": "A3",
            "subgroup": "relic",
            "rarity": rarity,
            "aspect": "1:1",
            "title": f"{rname} ({rarity})",
            "use_sw_refs": False,
            "brief": (
                f"Single cohesive distinctively-shaped sculpted tarot relic emblem '{rid}' ({rname}, rarity={rarity}): {rshape_en} "
                f"(source shape spec: {rshape_cn}; lore theme: {rtext_cn}). "
                "SILHOUETTE RULE: Make the relic's OWN natural silhouette fill the canvas cleanly — DO NOT enclose non-circular shapes (like boots, crowns, scales, scrolls, anvils, bells, feathers, chalices, mirrors) inside an extra circular coin disc! "
                f"Rarity palette accent: {accent}. Crisp bold carved silhouette readable even at small 28px UI size."
            ),
        })

    # Batch A3-3: 20 Runes from data/runes.json
    runes = json.loads((DATA_DIR / "runes.json").read_text(encoding="utf-8"))
    for u in runes:
        uid = u["id"]
        uname = u["name"]
        utext = u["text"]
        stone_shape, sigil_desc = RUNE_VISUAL_SPECS.get(
            uid, ("carved octagonal dark obsidian stone tablet with forged-brass bezel", f"luminous carved arcane sigil representing '{utext}'")
        )
        specs.append({
            "id": uid,
            "batch": "A3",
            "subgroup": "rune",
            "aspect": "1:1",
            "title": uname,
            "use_sw_refs": False,
            "brief": (
                f"Single cohesive astral rune talisman '{uid}' ({uname} — effect: {utext}): "
                f"A {stone_shape}, centered cleanly with a bold #090a10 ink rim and etched with a {sigil_desc}. "
                "Keep all glowing runes carved firmly INSIDE the solid stone tablet face (ZERO detached floating sparks outside!)."
            ),
        })

    # Batch D: 32 Events dynamically from data/events.json
    events = json.loads((DATA_DIR / "events.json").read_text(encoding="utf-8"))
    for ev in events:
        eid = ev["id"]
        ename = ev["name"]
        ekind = ev.get("kind", "upright")
        etext = ev["text"]
        char_id = ev.get("cameo") or ev.get("main_only")
        extra_scene = EVENT_SCENE_EXTRAS.get(eid, "")
        specs.append({
            "id": eid,
            "batch": "D",
            "subgroup": "event",
            "kind": ekind,
            "char_id": char_id,
            "aspect": "4:3",
            "title": f"{ename} ({ekind})",
            "use_sw_refs": not bool(char_id),
            "char_ref": str(CHAR_REFS[char_id]) if char_id and char_id in CHAR_REFS else None,
            "brief": (
                f"Event scene '{eid}' ({ename}, tone={ekind}): {extra_scene} "
                f"Narrative context: {etext}"
            ),
        })

    return specs


def build_prompt(spec: dict, attempt: int, last_reason: str = "") -> tuple[str, list[Path]]:
    batch = spec["batch"]
    refs: list[Path] = []

    if batch == "A":
        if spec.get("use_sw_refs") and SW3_REF.is_file() and SW6_REF.is_file():
            refs = [SW3_REF, SW6_REF]
        esc = (
            f"\nRETRY ESCALATION (Attempt {attempt}/3 — fix: {last_reason}): "
            "Keep central/lower-center floor flat, dark, quiet, and unobstructed! ZERO characters, ZERO text/numerals/frames."
            if attempt > 1 else ""
        )
        prompt = f"{WOODCUT_ARENA_STYLE}{esc}\n\nSCENE BRIEF ({spec['id']} — {spec['title']}):\n{spec['brief']}"
        return prompt, refs

    if batch == "A2":
        if spec.get("use_sw_refs") and SW3_REF.is_file() and SW6_REF.is_file():
            refs = [SW3_REF, SW6_REF]
        esc = (
            f"\nRETRY ESCALATION (Attempt {attempt}/3 — fix: {last_reason}): "
            "STRICTLY ZERO text, letters, or Roman numerals! Symmetrical 3:4 dark obsidian & forged-brass Tarot card art."
            if attempt > 1 else ""
        )
        prompt = f"{FATE_CARD_STYLE}{esc}\n\nTAROT CARD BRIEF ({spec['id']} — {spec['title']}):\n{spec['brief']}"
        return prompt, refs

    if batch == "A3":
        # Pure #FFFFFF background icons — NEVER attach dark starry SW3/SW6 refs (causes dark bg leakage!)
        esc = (
            f"\nRETRY ESCALATION (Attempt {attempt}/3 — fix: {last_reason}): "
            "MUST sit on 100% flat pure #FFFFFF white backdrop with ZERO shadow, ZERO dark box/backdrop, "
            "ZERO detached floating specks/sparks, 12% clean white margin on ALL 4 sides, and solid thick #090a10 outer ink outline!"
            if attempt > 1 else ""
        )
        prompt = f"{ICON_STYLE_LOCK}{esc}\n\nICON DESIGN BRIEF ({spec['id']} — {spec['title']}):\n{spec['brief']}"
        return prompt, refs

    # Batch D: 32 Events (4:3)
    char_id = spec.get("char_id")
    char_ref_str = spec.get("char_ref")
    if char_id and char_ref_str and Path(char_ref_str).is_file():
        refs = [Path(char_ref_str)]
        trait_desc = CHAR_TRAITS.get(char_id, "")
        style = (
            "DARK GOTHIC-TAROT CHIAROSCURO ANIME EVENT ILLUSTRATION (4:3 HORIZONTAL FULL-BLEED): "
            "Render ONE single unified atmospheric 4:3 event scene depicting the EXACT girl from the attached character reference sheet "
            "placed inside a brooding obsidian-emerald (#090a10..#121c1a) & antique forged-brass (#d6b267) gothic-tarot architectural setting with dramatic chiaroscuro rim lighting. "
            f"CHARACTER TRAITS TO MATCH FAITHFULLY ({char_id}): {trait_desc}. "
            "DO NOT reproduce any multi-view turnaround layout, palette squares, or Chinese/English text labels from the reference sheet! "
            "Leave 10%-14% headroom above horns/ears/ahoge/head, 8% clear horizontal breathing room, ZERO borders, ZERO Tarot card frames, ZERO text or Roman numerals."
        )
    else:
        if SW3_REF.is_file() and SW6_REF.is_file():
            refs = [SW3_REF, SW6_REF]
        tone_note = (
            "Eerie ominous violet-crimson reversed Tarot twilight tension"
            if spec.get("kind") == "reversed"
            else "Solemn mystical emerald-gold upright Tarot twilight sanctuary glow"
        )
        style = (
            "STYLE LOCK TO ATTACHED WOODCUT REFERENCE CARDS (Sword 3 & Sword 6): "
            "Native 4:3 horizontal full-bleed dark gothic-tarot woodcut scene illustration with thick carved #090a10 black ink outlines, "
            "crisp straight ink line hatching, and 3-tone flat cel shading in obsidian-emerald (#090a10..#121c1a), muted slate, and antique forged-brass (#d6b267). "
            f"ATMOSPHERIC TONE: {tone_note}. "
            "Keep 10%-14% clean headroom above heads/arches/props and 8% side breathing room. "
            "STRICTLY NO oil-paint blur, NO Van Gogh sky swirls, ZERO borders, ZERO Tarot frames, ZERO text, ZERO Roman numerals."
        )
    esc = (
        f"\nRETRY ESCALATION (Attempt {attempt}/3 — fix: {last_reason}): "
        "Render ONE clean unclipped 4:3 full-bleed scene matching the brief/character cleanly — ZERO text/frames/collages, ZERO clipped heads/props."
        if attempt > 1 else ""
    )
    prompt = f"{style}{esc}\n\nEVENT ILLUSTRATION BRIEF ({spec['id']} — {spec['title']}):\n{spec['brief']}"
    return prompt, refs


def run_qa_gate(client: genai.Client, img_bytes: bytes, spec: dict, on_429) -> tuple[dict, dict]:
    batch = spec["batch"]
    parts: list = [types.Part.from_bytes(data=img_bytes, mime_type="image/png")]

    if batch == "A":
        qa_text = (
            f"Inspect this 16:9 game backdrop for '{spec['id']}' ({spec['title']}):\n"
            f"Brief: {spec['brief']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"is_dark_gothic_woodcut_style": bool, "quiet_readable_center_floor": bool, '
            '"has_characters_or_monsters": bool, "has_text_or_border": bool, "matches_brief": bool, "passed": bool, "reason": str}\n'
            "Rules for passed=true:\n"
            "- is_dark_gothic_woodcut_style: true if crisp dark obsidian-emerald & antique-brass gothic-tarot carved ink style (no bright daytime sky or cartoon rainbow).\n"
            "- quiet_readable_center_floor: true if central & lower-center area is dark, calm, and uncluttered (for star_chart_bg, low-contrast subtle compass circles/lines are expected & GOOD; only fail if cluttered or bright!).\n"
            "- has_characters_or_monsters: false ONLY if ZERO people or monsters appear.\n"
            "- has_text_or_border: false ONLY if ZERO letters, words, Roman numerals, or outer picture frame.\n"
            "- matches_brief: true."
        )
    elif batch == "A2":
        qa_text = (
            f"Inspect this 3:4 Tarot card graphic for '{spec['id']}' ({spec['title']}):\n"
            f"Brief: {spec['brief']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"is_dark_gothic_tarot_card": bool, "clean_vertical_composition": bool, '
            '"has_text_or_numerals": bool, "matches_brief": bool, "passed": bool, "reason": str}\n'
            "Rules: dark obsidian + forged brass tarot aesthetic, unclipped 3:4 symmetry/framing, ZERO text/letters/Roman numerals, matches_brief=true."
        )
    elif batch == "A3":
        qa_text = (
            f"Inspect this 1:1 transparent-cutout source icon '{spec['id']}' ({spec['title']}):\n"
            f"Brief: {spec['brief']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"is_pure_solid_white_bg": bool, "has_floor_shadow_or_dark_box": bool, '
            '"has_severe_detached_debris": bool, "full_object_unclipped": bool, '
            '"bold_dark_ink_closed_silhouette": bool, "has_text_or_numerals": bool, "matches_brief": bool, "passed": bool, "reason": str}\n'
            "Strict rules for passed=true:\n"
            "- is_pure_solid_white_bg: true ONLY if background outside icon is uniform flat pure #FFFFFF white.\n"
            "- has_floor_shadow_or_dark_box: false ONLY if ZERO floor shadow, ZERO ground smudge, ZERO dark card square behind the icon.\n"
            "- has_severe_detached_debris: false if single cohesive emblem (ignore tiny 1-2px dust motes; fail ONLY if multiple disconnected objects or large scattered sparks/smoke clouds).\n"
            "- full_object_unclipped: true ONLY if the entire icon sits cleanly inside canvas with visible white margin on all 4 edges.\n"
            "- bold_dark_ink_closed_silhouette: true ONLY if outer edge is enclosed by dark #090a10 ink outline.\n"
            "- has_text_or_numerals: false ONLY if ZERO words, letters, or Roman numerals (abstract geometric rune sigils carved inside stone are ALLOWED!).\n"
            "- matches_brief: true."
        )
    else:  # Batch D
        char_ref = spec.get("char_ref")
        extra_note = ""
        if char_ref and Path(char_ref).is_file():
            parts.append(types.Part.from_bytes(data=Path(char_ref).read_bytes(), mime_type=mime_for(Path(char_ref))))
            extra_note = (
                "Image 2 is the character reference sheet. Verify Image 1 matches the character's key traits "
                "(hair, ears/horns/ahoge, eye color, outfit) AND is ONE single 4:3 scene (NOT a multi-view turnaround collage!).\n"
            )
        qa_text = (
            f"{extra_note}"
            f"Inspect Image 1 (4:3 event illustration) for '{spec['id']}' ({spec['title']}):\n"
            f"Brief: {spec['brief']}\n"
            "Return JSON ONLY with exact keys:\n"
            '{"dark_gothic_tarot_atmosphere": bool, "single_scene_no_collage": bool, '
            '"unclipped_subjects": bool, "has_text_or_frame": bool, "matches_brief": bool, "passed": bool, "reason": str}\n'
            "Rules for passed=true: cohesive dark obsidian-emerald & antique-brass tarot mood, ONE unified scene (not multi-view collage), "
            "key heads/props unclipped, ZERO text/Roman numerals/thick card frame, matches_brief=true."
        )

    resp = call_with_429_backoff(
        lambda: client.models.generate_content(
            model=QA_MODEL,
            contents=parts + [qa_text],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        ),
        label=f"{spec['id']} QA",
        on_429=on_429,
    )
    usage = getattr(resp, "usage_metadata", None)
    qa_usage = {
        "prompt_tokens": getattr(usage, "prompt_token_count", 0) or 0,
        "candidates_tokens": getattr(usage, "candidates_token_count", 0) or 0,
        "thoughts_tokens": getattr(usage, "thoughts_token_count", 0) or 0,
        "cost_usd": calc_qa_cost_usd(usage),
    }
    raw_txt = (resp.text or "{}").strip()
    try:
        m = re.search(r"\{.*\}", raw_txt, re.S)
        parsed = json.loads(m.group(0) if m else raw_txt)
    except Exception:
        parsed = {"passed": False, "reason": f"Invalid JSON from QA: {raw_txt[:160]}"}

    if batch == "A":
        strict_pass = (
            bool(parsed.get("passed"))
            and bool(parsed.get("is_dark_gothic_woodcut_style"))
            and bool(parsed.get("quiet_readable_center_floor"))
            and (not bool(parsed.get("has_characters_or_monsters")))
            and (not bool(parsed.get("has_text_or_border")))
            and bool(parsed.get("matches_brief"))
        )
    elif batch == "A2":
        strict_pass = (
            bool(parsed.get("passed"))
            and bool(parsed.get("is_dark_gothic_tarot_card"))
            and bool(parsed.get("clean_vertical_composition"))
            and (not bool(parsed.get("has_text_or_numerals")))
            and bool(parsed.get("matches_brief"))
        )
    elif batch == "A3":
        strict_pass = (
            bool(parsed.get("passed"))
            and bool(parsed.get("is_pure_solid_white_bg"))
            and (not bool(parsed.get("has_floor_shadow_or_dark_box")))
            and (not bool(parsed.get("has_severe_detached_debris")))
            and bool(parsed.get("full_object_unclipped"))
            and bool(parsed.get("bold_dark_ink_closed_silhouette"))
            and (not bool(parsed.get("has_text_or_numerals")))
            and bool(parsed.get("matches_brief"))
        )
    else:
        strict_pass = (
            bool(parsed.get("passed"))
            and bool(parsed.get("dark_gothic_tarot_atmosphere"))
            and bool(parsed.get("single_scene_no_collage"))
            and bool(parsed.get("unclipped_subjects"))
            and (not bool(parsed.get("has_text_or_frame")))
            and bool(parsed.get("matches_brief"))
        )
    parsed["passed"] = strict_pass
    return parsed, qa_usage


def load_existing_state() -> dict:
    if REPORT_PATH.is_file():
        try:
            data = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("results"), list):
                return data
        except Exception:
            pass
    return {
        "total_gen_calls": 0,
        "total_qa_calls": 0,
        "total_429_events": 0,
        "total_retries_qa": 0,
        "total_gen_cost_usd": 0.0,
        "total_qa_cost_usd": 0.0,
        "spent_usd": 0.0,
        "results": [],
    }


def save_report(
    *,
    all_specs: list[dict],
    records_by_id: dict[str, dict],
    total_gen_calls: int,
    total_qa_calls: int,
    total_429: int,
    total_retries_qa: int,
    total_gen_cost_usd: float,
    total_qa_cost_usd: float,
    budget_stopped: bool,
    rate_limited_paused: bool = False,
) -> None:
    ordered_ids = [s["id"] for s in all_specs]
    ordered_results = [records_by_id[aid] for aid in ordered_ids if aid in records_by_id]
    qa_failed = [r for r in ordered_results if r.get("status") == "qa_failed"]
    remaining = [
        {"id": s["id"], "batch": s["batch"], "status": records_by_id[s["id"]].get("status") if s["id"] in records_by_id else "not_started"}
        for s in all_specs
        if records_by_id.get(s["id"], {}).get("status") != "generated"
    ]
    batch_stats: dict[str, dict] = {}
    for b in ("A", "A2", "A3", "D"):
        b_specs = [s for s in all_specs if s["batch"] == b]
        b_gen = sum(1 for s in b_specs if records_by_id.get(s["id"], {}).get("status") == "generated")
        b_fail = sum(1 for s in b_specs if records_by_id.get(s["id"], {}).get("status") == "qa_failed")
        batch_stats[b] = {"target": len(b_specs), "generated": b_gen, "qa_failed": b_fail, "remaining": len(b_specs) - b_gen}

    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)
    summary = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "gen_model": GEN_MODEL,
        "qa_model": QA_MODEL,
        "concurrency": 1,
        "budget_cap_usd": BUDGET_CAP_USD,
        "precall_buffer_usd": PRECALL_BUFFER_USD,
        "budget_stopped": budget_stopped,
        "rate_limited_paused": rate_limited_paused,
        "spent_usd": spent_usd,
        "remaining_budget_usd": round(max(0.0, BUDGET_CAP_USD - spent_usd), 6),
        "total_target": len(all_specs),
        "generated": sum(1 for r in ordered_results if r.get("status") == "generated"),
        "qa_failed": len(qa_failed),
        "remaining": len(remaining),
        "batch_stats": batch_stats,
        "total_gen_calls": total_gen_calls,
        "total_qa_calls": total_qa_calls,
        "total_429_events": total_429,
        "total_retries_qa": total_retries_qa,
        "total_gen_cost_usd": round(total_gen_cost_usd, 6),
        "total_qa_cost_usd": round(total_qa_cost_usd, 6),
        "qa_failed_ids": [r["id"] for r in qa_failed],
        "remaining_ids": remaining,
        "results": ordered_results,
    }
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", default="ALL", help="Comma-separated batches: A, A2, A3, D, or ALL")
    parser.add_argument("--ids", default="", help="Optional comma-separated asset IDs")
    parser.add_argument("--force", action="store_true", help="Regenerate even if raw/<id>.png already exists")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    all_specs = build_all_specs()
    assert len(all_specs) == 111, f"Expected 111 total asset specs, got {len(all_specs)}"

    sel_batches = {x.strip().upper() for x in args.batch.split(",") if x.strip()}
    sel_ids = {x.strip() for x in args.ids.split(",") if x.strip()}

    if sel_ids:
        known = {s["id"] for s in all_specs}
        unknown = sel_ids - known
        if unknown:
            raise ValueError(f"Unknown asset IDs: {sorted(unknown)}")
        target_specs = [s for s in all_specs if s["id"] in sel_ids]
    elif "ALL" in sel_batches:
        target_specs = list(all_specs)
    else:
        valid_b = {"A", "A2", "A3", "D"}
        unknown_b = sel_batches - valid_b
        if unknown_b:
            raise ValueError(f"Unknown batches: {sorted(unknown_b)}")
        target_specs = [s for s in all_specs if s["batch"] in sel_batches]

    state = load_existing_state()
    records_by_id: dict[str, dict] = {
        r["id"]: r for r in state.get("results", []) if isinstance(r, dict) and "id" in r
    }
    total_gen_calls = int(state.get("total_gen_calls", 0))
    total_qa_calls = int(state.get("total_qa_calls", 0))
    total_429 = int(state.get("total_429_events", 0))
    total_retries_qa = int(state.get("total_retries_qa", 0))
    total_gen_cost_usd = float(state.get("total_gen_cost_usd", 0.0))
    total_qa_cost_usd = float(state.get("total_qa_cost_usd", 0.0))
    spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)
    budget_stopped = False
    rate_limited_paused = False

    print(
        f"=== World Assets Generator: {len(target_specs)}/{len(all_specs)} targets | "
        f"batches={sorted(sel_batches)} | spent=${spent_usd:.4f} / ${BUDGET_CAP_USD:.2f} ===",
        flush=True,
    )

    for idx, spec in enumerate(target_specs):
        aid = spec["id"]
        out_path = RAW_DIR / f"{aid}.png"
        prev_rec = records_by_id.get(aid)

        if not args.force and out_path.is_file() and out_path.stat().st_size > 10_000:
            if prev_rec is None or prev_rec.get("status") != "generated":
                records_by_id[aid] = {
                    "id": aid,
                    "batch": spec["batch"],
                    "aspect": spec["aspect"],
                    "title": spec["title"],
                    "status": "generated",
                    "path": str(out_path),
                    "bytes": out_path.stat().st_size,
                    "attempts": prev_rec.get("attempts", 0) if prev_rec else 0,
                    "retries_429": prev_rec.get("retries_429", 0) if prev_rec else 0,
                    "rejected_attempts": prev_rec.get("rejected_attempts", 0) if prev_rec else 0,
                    "failed_attempts": prev_rec.get("failed_attempts", 0) if prev_rec else 0,
                    "gen_cost_usd": prev_rec.get("gen_cost_usd", 0.0) if prev_rec else 0.0,
                    "qa_cost_usd": prev_rec.get("qa_cost_usd", 0.0) if prev_rec else 0.0,
                    "errors": prev_rec.get("errors", []) if prev_rec else [],
                    "attempt_logs": prev_rec.get("attempt_logs", []) if prev_rec else [],
                }
            print(f"[{idx+1}/{len(target_specs)}] SKIP existing {aid}", flush=True)
            continue

        t0 = time.monotonic()
        retries_429 = 0
        rejected_attempts = 0
        non429_errors = 0
        errors: list[str] = []
        attempt_logs: list[dict] = []
        asset_gen_cost = float(prev_rec.get("gen_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        asset_qa_cost = float(prev_rec.get("qa_cost_usd", 0.0)) if (args.force and prev_rec) else 0.0
        final_rec: dict | None = None
        last_reason = ""

        def on_429_event(exc: Exception) -> None:
            nonlocal retries_429, total_429
            retries_429 += 1
            total_429 += 1
            errors.append(f"429: {str(exc)[:180]}")

        qa_attempt = 0
        while qa_attempt < MAX_QA_ATTEMPTS:
            if spent_usd + PRECALL_BUFFER_USD > BUDGET_CAP_USD:
                print(f"[BUDGET STOP] spent=${spent_usd:.4f} + ${PRECALL_BUFFER_USD:.2f} > ${BUDGET_CAP_USD:.2f}. Halting before {aid}!", flush=True)
                budget_stopped = True
                break

            attempt_num = qa_attempt + 1
            prompt_txt, refs = build_prompt(spec, attempt_num, last_reason=last_reason)
            print(
                f"[{idx+1}/{len(target_specs)}] [{spec['batch']} {spec['aspect']}] {aid} "
                f"attempt {attempt_num}/{MAX_QA_ATTEMPTS} refs={[r.name for r in refs]} spent=${spent_usd:.4f}",
                flush=True,
            )

            try:
                content_parts = [
                    types.Part.from_bytes(data=rp.read_bytes(), mime_type=mime_for(rp))
                    for rp in refs
                ] + [prompt_txt]

                def do_gen():
                    nonlocal total_gen_calls
                    total_gen_calls += 1
                    return client.models.generate_content(
                        model=GEN_MODEL,
                        contents=content_parts,
                        config=types.GenerateContentConfig(
                            response_modalities=["IMAGE"],
                            image_config=types.ImageConfig(
                                aspect_ratio=spec["aspect"],
                                image_size="1K",
                                output_mime_type="image/png",
                            ),
                        ),
                    )

                resp = call_with_429_backoff(do_gen, label=f"{aid} gen", on_429=on_429_event)
                img_bytes = extract_final_image_bytes(resp)
                usage = getattr(resp, "usage_metadata", None)
                att_gen_cost = calc_gen_cost_usd(usage)
                asset_gen_cost += att_gen_cost
                total_gen_cost_usd += att_gen_cost
                spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                qa_attempt += 1
                total_qa_calls += 1
                qa, qa_usage = run_qa_gate(client, img_bytes, spec, on_429=on_429_event)
                asset_qa_cost += qa_usage["cost_usd"]
                total_qa_cost_usd += qa_usage["cost_usd"]
                spent_usd = round(total_gen_cost_usd + total_qa_cost_usd, 6)

                passed = bool(qa.get("passed"))
                last_reason = str(qa.get("reason", ""))[:180]
                attempt_logs.append({
                    "attempt": qa_attempt,
                    "refs": [r.name for r in refs],
                    "bytes": len(img_bytes),
                    "gen_cost_usd": att_gen_cost,
                    "qa_usage": qa_usage,
                    "qa": qa,
                })
                print(
                    f"  -> Gen OK ({len(img_bytes)} B, ${att_gen_cost:.4f}, total=${spent_usd:.4f}), QA pass={passed}: {last_reason}",
                    flush=True,
                )

                if passed:
                    out_path.write_bytes(img_bytes)
                    final_rec = {
                        "id": aid,
                        "batch": spec["batch"],
                        "aspect": spec["aspect"],
                        "title": spec["title"],
                        "status": "generated",
                        "path": str(out_path),
                        "bytes": len(img_bytes),
                        "attempts": qa_attempt,
                        "retries_429": retries_429,
                        "rejected_attempts": rejected_attempts,
                        "failed_attempts": non429_errors,
                        "gen_cost_usd": round(asset_gen_cost, 6),
                        "qa_cost_usd": round(asset_qa_cost, 6),
                        "errors": errors,
                        "elapsed_s": round(time.monotonic() - t0, 2),
                        "attempt_logs": attempt_logs,
                    }
                    break
                else:
                    rejected_attempts += 1
                    total_retries_qa += 1
                    rej_path = REJECTED_DIR / f"{aid}_rej_attempt{qa_attempt}.png"
                    rej_path.write_bytes(img_bytes)
                    if qa_attempt < MAX_QA_ATTEMPTS:
                        time.sleep(1.5)

            except RateLimitPauseError as rle:
                print(f"  -> [RATE LIMIT PAUSE] {rle}", flush=True)
                rate_limited_paused = True
                errors.append(str(rle))
                break
            except Exception as exc:
                err_str = f"{type(exc).__name__}: {exc}"
                errors.append(err_str[:400])
                non429_errors += 1
                print(f"  -> Non-429 ERR ({non429_errors}/{MAX_NON429_ERRORS}): {err_str[:220]}", flush=True)
                if non429_errors >= MAX_NON429_ERRORS:
                    break
                time.sleep(RETRY_WAIT_OTHER_SEC)

        if budget_stopped or rate_limited_paused:
            records_by_id[aid] = {
                "id": aid,
                "batch": spec["batch"],
                "aspect": spec["aspect"],
                "title": spec["title"],
                "status": "budget_stopped" if budget_stopped else "rate_limited_paused",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(asset_gen_cost, 6),
                "qa_cost_usd": round(asset_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }
            save_report(
                all_specs=all_specs,
                records_by_id=records_by_id,
                total_gen_calls=total_gen_calls,
                total_qa_calls=total_qa_calls,
                total_429=total_429,
                total_retries_qa=total_retries_qa,
                total_gen_cost_usd=total_gen_cost_usd,
                total_qa_cost_usd=total_qa_cost_usd,
                budget_stopped=budget_stopped,
                rate_limited_paused=rate_limited_paused,
            )
            break

        if final_rec is None:
            final_rec = {
                "id": aid,
                "batch": spec["batch"],
                "aspect": spec["aspect"],
                "title": spec["title"],
                "status": "qa_failed" if len(attempt_logs) > 0 else "error_failed",
                "path": None,
                "bytes": 0,
                "attempts": len(attempt_logs),
                "retries_429": retries_429,
                "rejected_attempts": rejected_attempts,
                "failed_attempts": non429_errors,
                "gen_cost_usd": round(asset_gen_cost, 6),
                "qa_cost_usd": round(asset_qa_cost, 6),
                "errors": errors,
                "elapsed_s": round(time.monotonic() - t0, 2),
                "attempt_logs": attempt_logs,
            }

        records_by_id[aid] = final_rec
        save_report(
            all_specs=all_specs,
            records_by_id=records_by_id,
            total_gen_calls=total_gen_calls,
            total_qa_calls=total_qa_calls,
            total_429=total_429,
            total_retries_qa=total_retries_qa,
            total_gen_cost_usd=total_gen_cost_usd,
            total_qa_cost_usd=total_qa_cost_usd,
            budget_stopped=False,
            rate_limited_paused=False,
        )
        if idx < len(target_specs) - 1:
            time.sleep(INTER_CALL_PAUSE_SEC)

    print(
        f"[FINISH] spent_usd=${spent_usd:.4f} gen_calls={total_gen_calls} qa_calls={total_qa_calls} 429s={total_429} budget_stopped={budget_stopped}",
        flush=True,
    )
    return 2 if rate_limited_paused else 0


if __name__ == "__main__":
    raise SystemExit(main())
