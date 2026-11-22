#!/usr/bin/env python3
"""
Plan III Full 183-Card Manifest (B2 -> B8) for AI Tarot Spire (v5 Native 4:3).
Validates exact completeness against data/*.json and verifies all reference files exist.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\82362\.gemini\antigravity\scratch\ai_tarot_spire")
V5_DIR = ROOT / "美术母版" / "卡牌风格方案_v5_分层测试"
V5_RAW_LEGACY = V5_DIR / "raw"
RWS_RAW = ROOT / "美术母版" / "韦特1909公共领域母版" / "raw"
CHAR_REF = ROOT / "美术母版" / "标准人设参考" / "upload_lite"

SW3_REF = V5_RAW_LEGACY / "v5_raw_sword_03.png"
SW6_REF = V5_RAW_LEGACY / "v5_raw_sword_06.png"

V5_BATCH1_20_IDS: set[str] = {
    "cup_01", "cup_05", "cup_03", "cup_queen",
    "wand_01", "wand_03", "wand_06", "wand_queen",
    "coin_01", "coin_08", "coin_03", "coin_king",
    "chatgpt_c08", "claude_c08", "gemini_c08",
    "legend_chariot", "legend_death",
    "claude_c01", "gemini_c01", "qwen_c01",
}

V4_C01_IDS: list[str] = ["grok_c01", "deepseek_c01", "chatgpt_c01", "kimi_c01"]

CHAR_REFS: dict[str, Path] = {
    "chatgpt": CHAR_REF / "ref_gpt.jpg",
    "claude": CHAR_REF / "ref_claude.jpg",
    "deepseek": CHAR_REF / "ref_deepseek_mini.jpg",  # 用户要求清单明确：DeepSeek 用缩小版
    "gemini": CHAR_REF / "ref_gemini.jpg",
    "glm": CHAR_REF / "ref_glm.jpg",
    "grok": CHAR_REF / "ref_grok.jpg",
    "kimi": CHAR_REF / "ref_kimi.jpg",
    "qwen": CHAR_REF / "ref_qwen.jpg",
}

# =====================================================================
# B2: 14 Swords (Native 4:3 Regen) + deepseek_c08 (15 Cards)
# =====================================================================
B2_JOBS: list[dict] = [
    {
        "batch": "B2", "card_id": "sword_01", "name": "宝剑王牌·破晓初锋", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Swords01.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Hand emerging from dark woodcut clouds gripping ONE upright sword with crown encircling upper tip; crisp 4:3 margins.",
        "prompt": (
            "Use the THIRD attached 1909 Ace of Swords strictly as loose vertical gesture inspiration (NOT its cream sky): "
            "In a brooding #090a10 storm dusk, ONE stern hand emerges from crisp flat-carved slate-indigo woodcut clouds, "
            "firmly gripping ONE solemn ornate double-edged sovereign sword pointing vertically upward, crowned near its tip with an antique solar-gold diadem "
            "(the ONLY Sword card featuring a sword as central monument; strictly 1 sword total). Distant dark jagged mountain peaks below and crisp straight ink wind hatches. "
            "Leave 12% sky headroom above crown/tip so sword and crown stay 100% unclipped inside 4:3."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_02", "name": "宝剑二·双刃守势", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Swords02.png",
        "min_phys": 2, "max_phys": 2, "allow_human": True,
        "scene_check": "Blindfolded woman seated on stone bench beside calm midnight coastal waters crossing both arms to hug TWO plain steel swords.",
        "prompt": (
            "Use the THIRD attached 1909 Two of Swords for calm blindfolded cross-armed pose, rendered in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A solitary blindfolded woman in slate-grey draped robes sits stoically on a low carved stone bench beside tranquil straight-hatched midnight sea under a slender crescent moon. "
            "Her arms are crossed tightly over her chest hugging TWO plain stark cold-steel short-to-medium blades held firmly in her hands across her shoulders "
            "(strictly 2 held swords total, never floating, clean 10%+ headroom above both blade tips and head)."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_03", "name": "宝剑三·裂风", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 2, "allow_human": True,
        "scene_check": "Deep crimson sculpted woodcut heart pierced cleanly in X-cross by TWO antique swords against dark rainclouds; full hilts and tips inside 4:3.",
        "prompt": (
            "Recompose the FIRST attached benchmark plate (Sword 3 crimson heart pierced by two crossed swords) into a NATIVE 4:3 HORIZONTAL full-bleed woodcut without any bottom black fade bar: "
            "Centered cleanly in dark #090a10 storm clouds and straight diagonal ink rain streaks sits ONE sculpted deep-crimson woodcut heart pierced cleanly in an X-cross by strictly TWO ornate antique steel-and-brass swords "
            "(strictly 2 crossed swords piercing the heart, faint silver-cyan wind wisps flanking left/right). Keep BOTH sword pommels and BOTH pointed tips comfortably inside 10% margins."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_04", "name": "宝剑四·沉寂", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 0, "max_phys": 0, "allow_human": True,
        "scene_check": "Sleeping carved limestone knight effigy praying calmly atop a dark Gothic tomb sarcophagus with ONE shallow stone bas-relief sword carved into the stone side; ZERO physical metal swords.",
        "prompt": (
            "Text-staged heavy-ink dark woodcut matching the EXACT thick black outlines and 3-tone flat cel shading of the FIRST TWO references (ZERO soft painterly washes, ZERO bright walls): "
            "Inside a shadowy #090a10 Gothic chapel alcove dimly lit by pale slate-cyan rays from an upper-left stained-glass lancet window, "
            "a weathered monochrome limestone knight effigy sculpture lies recumbent atop a dark carved stone sarcophagus tomb, eyes peacefully closed and gauntleted hands clasped in prayer. "
            "Chiseled shallowly INTO the front flat stone slab of the sarcophagus itself is ONE monochrome stone bas-relief sword carving of the exact same grey stone. "
            "STRICT ZERO-WEAPON RULE: Strictly ZERO physical metal swords anywhere — the upper chapel arches behind are dark empty stone with NO hanging wall swords."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_05", "name": "宝剑五·夺胜", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 2, "allow_human": True,
        "scene_check": "Smug cloaked victor clutching ONE notched iron blade while two defeated bowed figures walk away into twilight mist; at most ONE extra blade lying flat on dark ground (<=2 total).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut matching the FIRST TWO references (NO swirling clouds): "
            "Foreground-left, a smug cold-eyed victor in tattered dark indigo cloak smirks slyly while stooping to clutch ONE notched battle-worn iron sword propped firmly in hand, "
            "with AT MOST ONE scarred dull blade lying flat abandoned on the cracked dark soil near his boots (strictly <=2 physical swords total, zero floating blades, zero aligned fence). "
            "In the quiet flat-hatched background right beside still dark water, two defeated figures walk slowly away with bowed heads and slumped shoulders."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_06", "name": "宝剑六·渡风", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 2, "allow_human": True,
        "scene_check": "Ferryman poling dark wooden ferryboat carrying hooded cloaked passenger and TWO upright swords planted in boat prow from choppy waves toward calm dark horizon.",
        "prompt": (
            "Recompose the SECOND attached benchmark plate (Sword 6 dark ferryboat) into a NATIVE 4:3 HORIZONTAL full-bleed woodcut without any bottom black bar: "
            "Seen from rear three-quarter angle across midnight water, a silhouetted ferryman stands on the stern poling forward with a long wooden oar, "
            "carrying one bowed traveler wrapped in a heavy hooded slate-teal cloak seated calmly in the boat, with strictly TWO antique swords planted upright inside the wooden prow "
            "(strictly 2 grounded swords in the boat; restless ink-gold waves on the lower right transitioning smoothly into mirror-still calm water and distant shore on the left). Keep oar tip and sword hilts well below top edge."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_07", "name": "宝剑七·隐锋", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 0, "max_phys": 0, "allow_human": True,
        "scene_check": "Hunched hooded thief sneaking away from dark camp tents clutching ONE tied coarse burlap cloth-wrapped bundle in both arms (0 bare naked swords visible).",
        "prompt": (
            "Text-staged stealthy dark woodcut matching the FIRST TWO references: "
            "Outside a shadowed night military camp of peaked pavilion tents along the upper-left ridge, a sly hunched hooded thief tiptoes furtively rightward across dark earth looking stealthily back over shoulder. "
            "Hugged tightly in BOTH arms against their chest is ONE lumpy coarse brown-grey burlap cloth-wrapped bundle bound tightly with hemp twine — "
            "completely concealing all stolen blades inside opaque fabric so ZERO naked steel swords, hilts, or tips are visible anywhere (0 exposed swords total)."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_08", "name": "宝剑八·画地为牢", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 0, "max_phys": 0, "allow_human": True,
        "scene_check": "Blindfolded rope-bound woman standing hesitant in muddy marsh surrounded by long dark CAST SHADOWS shaped like an encircling cage of swords across the ground; ZERO physical metal swords, ZERO sky swirls.",
        "prompt": (
            "Text-staged heavy-ink dark woodcut matching the FIRST TWO references (STRICTLY straight parallel woodcut lines — ZERO Van Gogh spiral/swirl clouds!): "
            "Centered in a misty midnight marsh beneath flat quiet horizontal clouds and distant keep silhouette, a solitary young woman in muted tattered rust-crimson dress stands hesitant in shallow dark mud, "
            "blindfolded with pale grey cloth and loosely bound around arms/waist with coarse hemp rope. "
            "Cast flat across the wet dark mud and low mist around her feet are elongated, razor-sharp ink-black CAST SHADOWS shaped like an encircling ring of sword silhouettes trapping her like a dark shadow-cage. "
            "STRICT ZERO-WEAPON RULE: Strictly ZERO physical metal swords or wooden stakes planted in the ground or floating in air — ONLY flat dark cast shadows on the mud!"
        ),
    },
    {
        "batch": "B2", "card_id": "sword_09", "name": "宝剑九·梦魇低语", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 0, "max_phys": 0, "allow_human": True,
        "scene_check": "Sleeper sitting upright in bed hiding face in both hands; moonlight through Gothic window casts criss-crossing sword-like mullion shadows across dark wall behind; ZERO physical metal swords.",
        "prompt": (
            "Text-staged heavy-ink dark woodcut matching the EXACT thick black outlines and deep #090a10 3-tone shading of the FIRST TWO references (NO soft bright walls): "
            "In a pitch-dark nocturnal bedchamber, an agonized sleeper sits bolt upright in a carved dark wooden bed draped with a crimson-rose and antique-gold quilted blanket, burying their face tightly in both hands in sleepless dread. "
            "Pale silver-blue moonlight pouring from a tall arched leaded Gothic window casts sharp diagonal black window-mullion CAST SHADOWS across the dark obsidian stone wall behind the bed, forming eerie crossed sword-like shadow silhouettes. "
            "STRICT ZERO-WEAPON RULE: Strictly ZERO physical metal swords or hilts hanging or floating anywhere — ONLY architectural moonlight and dark wall shadows."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_10", "name": "宝剑十·终裁", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Cloaked traveler collapsed exhausted on flat dark earth before thin pale-gold dawn horizon with ONLY ONE broken rusted sword planted obliquely in earth beside them; ZERO blood/gore.",
        "prompt": (
            "Text-staged solemn dark woodcut dawn scene matching the FIRST TWO references (STRICTLY NO BLOOD, NO GORE, NO WEAPONS PIERCING BODY): "
            "On flat dark cracked earth beside calm black water, a weary cloaked traveler lies collapsed face-down in quiet stillness and surrender. "
            "Along the distant straight horizon beneath dark storm clouds, a narrow band of pale antique-gold dawn light breaks quietly. "
            "Planted crookedly into the dark soil beside the figure sits ONLY ONE weathered, snapped broken iron sword half-blade and hilt (strictly 1 broken weapon in soil total, zero bloodstains)."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_page", "name": "宝剑侍从·风讯追击", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Swords11.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Alert youth on windy craggy hillside gripping ONE nimble short-sword diagonally with both hands while glancing sharply over shoulder; straight wind lines.",
        "prompt": (
            "Use the THIRD attached 1909 Page of Swords for agile watchful stance, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A slender cloaked youth stands poised atop dark windswept rocks with grass bending under crisp straight diagonal wind-hatching lines (ZERO sky swirls!). "
            "They grip ONE nimble silver-steel short-sword aloft diagonally in both hands while twisting their head sharply back over their shoulder in alert vigilance (1 sword total, clean headroom above blade tip)."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_knight", "name": "宝剑骑士·疾驰审断", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Swords12.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Plated knight charging forward on galloping dark warhorse pointing ONE broadsword straight ahead; straight dynamic engraving lines.",
        "prompt": (
            "Use the THIRD attached 1909 Knight of Swords for dynamic forward charge pose, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "An armored steel knight leans low atop a muscular galloping dark warhorse across obsidian turf, thrusting ONE rugged cavalry broadsword straight forward ahead of him "
            "amid straight diagonal ink speed hatches and billowing cloak (1 sword total, ZERO spiral swirls, horse hooves and lance-sword tip 100% inside 4:3 edges)."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_queen", "name": "宝剑王后·空明之锋", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Swords13.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Solemn Queen enthroned on carved stone cloud seat holding ONE ceremonial sword upright in right hand and extending left hand calmly.",
        "prompt": (
            "Use the THIRD attached 1909 Queen of Swords for regal side-three-quarter enthroned posture, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A sharp-eyed solemn Queen in dark indigo-slate cloak sits erect upon a carved dark stone cloud throne, "
            "holding ONE slender silver-grey ceremonial sword vertically upright in her right hand while extending her left hand calmly forward in clear judgment "
            "(1 sword total, straight-hatched dusk clouds, 10%+ headroom above crown and sword tip)."
        ),
    },
    {
        "batch": "B2", "card_id": "sword_king", "name": "宝剑国王·万钧法度", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Swords14.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Authoritative crowned King seated frontally on carved stone throne holding ONE austere sovereign sword upright before chest.",
        "prompt": (
            "Use the THIRD attached 1909 King of Swords for square frontal enthroned silhouette, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A stern crowned King in deep charcoal and muted gold-trimmed robes sits squarely facing forward upon a massive carved obsidian-and-limestone throne, "
            "holding ONE austere dark-steel sovereign sword vertically upright before his body (1 sword total, crisp straight-hatched dark clouds, zero swirls, full crown and sword tip intact)."
        ),
    },
    {
        "batch": "B2", "card_id": "deepseek_c08", "name": "希望满溢", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["deepseek"], "allow_human": True,
        "scene_check": "Matches ref_deepseek_mini: compact cute whale-maid with cobalt-to-cyan wavy hair, top ahoge, twin dark-navy whale-fin ears + cyan ribbon bow on her ear, white ruffled maid headband, sapphire eyes, dark-navy maid dress & white apron with navy spouting-whale emblem on bib, forked navy whale tail curving behind, constellation whale & starry water ribbons; bust/upper-body >=60% inside 4:3 with full ahoge/ears headroom.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist heroic ultimate-skill painting of the EXACT compact whale-maid girl from the attached character reference sheet, matched with 100% anatomical and outfit fidelity: "
            "1) Vibrant cobalt-cerulean wavy hair fading to icy cyan tips with her signature curved top ahoge strand, sparkling sapphire eyes with warm blush, twin dark-navy whale-fin ears with soft cyan ribbon bow on her ear, and crisp white ruffled maid headband; "
            "2) Dressed in her exact dark-navy collared maid dress with small navy bow and sapphire brooch, crisp white ruffled bib apron prominently displaying the embroidered dark-navy spouting-whale emblem at chest/waist, white lace cuffs, and her dark-navy forked whale tail curving visibly behind her side with bright turquoise rim lighting; "
            "3) Arms gently outstretched welcoming cascading iridescent sapphire starlight ribbons and glowing water motes beneath a translucent glowing celestial constellation whale arcing through a deep midnight indigo cosmic nebula; "
            "4) Delicate hairline antique-gold Art Nouveau corner filigree nestled strictly in the extreme outer 4% corners. "
            "Frame her intimately chest/waist-up occupying >=60% of the canvas so face and eyes read crisp at small scale, while keeping 12% cosmic headroom above the curved ahoge and keeping whale tail tip intact inside 4:3 margins!"
        ),
    },
]

# =====================================================================
# B3: Remaining 30 Public Minor Arcana (10 Cups + 10 Wands + 10 Coins)
# =====================================================================
B3_JOBS: list[dict] = [
    # --- Cups (10) ---
    {
        "batch": "B3", "card_id": "cup_02", "name": "圣杯二·双潮交映", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Cups02.png",
        "min_phys": 2, "max_phys": 2, "allow_human": True,
        "scene_check": "Two youths facing each other in twilight meadow each raising ONE ornate bronze chalice in mutual pledge; ZERO floating extra cups.",
        "prompt": (
            "Use the THIRD attached 1909 Two of Cups for two facing figures extending a shared toast, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "In a quiet twilight garden beside distant low hills, a young man and young woman in muted crimson-slate and ivory robes step toward one another in sincere pledge, "
            "each gripping strictly ONE antique brass chalice extended warmly toward the center (2 held cups total; weave only subtle straight-hatched silver water mist between the two rims, NO floating wingless/winged symbols or extra cups)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_04", "name": "圣杯四·静水微澜", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 3, "allow_human": True,
        "scene_check": "Contemplative youth sitting cross-legged beneath gnarled dark tree staring gloomily at AT MOST 3 grounded chalices resting firmly on mossy soil/root (ZERO floating cups).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut narrative matching the FIRST TWO references: "
            "Resting with crossed arms and downcast gaze beneath the heavy roots of a gnarled ancient oak beside still dark water, a solitary brooding youth in slate-blue tunic sits deep in detached reflection. "
            "Grounded solidly on flat mossy soil right before his knees sit strictly THREE upright antique bronze chalices (<=3 physical cups total, firmly planted on ground/root — NEVER 4 cups, ZERO floating cloud hand or hovering goblet!)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_06", "name": "圣杯六·旧泉回甘", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 3, "allow_human": True,
        "scene_check": "Gentle cloaked youth in quiet stone courtyard offering ONE flower-filled bronze chalice to a companion while 1-2 more flower cups rest solidly on stone pedestals (<=3 cups total).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut memory scene matching the FIRST TWO references: "
            "Inside a quiet stone-walled medieval courtyard at twilight, an older cloaked youth bends gently forward to offer ONE engraved bronze chalice blooming with pale star-lilies into the hands of a grateful smaller companion, "
            "while AT MOST TWO other flower-filled bronze chalices rest solidly atop carved low stone garden pedestals nearby (strictly <=3 physical cups total, ZERO floating goblets)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_07", "name": "圣杯七·雾镜幻潮", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 2, "allow_human": True,
        "scene_check": "Silhouetted dreamer standing on dark stone terrace gazing into luminous mist rising from AT MOST 2 grounded chalices on a carved stone parapet (ZERO 7 floating cups).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut dream scene matching the FIRST TWO references (NO sky swirls): "
            "Seen from rear-three-quarter silhouette standing on a dark stone balcony overlooking moonlit fog, a cloaked dreamer raises one hand in wonder while gazing into curling pale mist rising off "
            "strictly TWO ornate bronze chalices resting solidly on the stone parapet before them, whose faint mist shadows hint at distant castle spires and serpent shapes "
            "(strictly <=2 physical cups seated solidly on stone — NEVER 7 floating cups in the clouds!)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_08", "name": "圣杯八·退潮独行", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 3, "allow_human": True,
        "scene_check": "Cloaked pilgrim leaning on wooden walking staff ascending dark rocky hills under crescent moon, leaving AT MOST 3 grounded bronze cups sitting unevenly on shore stones behind (ZERO 8-cup stack).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut departure scene matching the FIRST TWO references: "
            "Beneath a pale silver-gold waning crescent moon over jagged twilight crags, a solitary traveler wrapped in a long muted crimson cloak leans on a wooden walking stick, turning their back on a quiet dark tidal inlet to climb toward distant mountain peaks. "
            "Abandoned solidly on the dark flat shore rocks in the lower foreground sit strictly THREE unevenly placed dull bronze goblets (<=3 physical cups total — NEVER 8 stacked cups, ZERO floating objects)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_09", "name": "圣杯九·满月祈愿", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 3, "allow_human": True,
        "scene_check": "Contented merchant/patron seated smiling with folded arms on wooden bench before draped midnight curtain, with AT MOST 3 goblets resting solidly on oak table beside him (ZERO 9-cup wall array).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut contentment scene matching the FIRST TWO references: "
            "Seated comfortably with arms folded and a calm satisfied smile upon a carved wooden bench before a heavy draped midnight-blue velvet curtain, a bearded patron in rich muted crimson-and-ochre tunic enjoys quiet fulfillment. "
            "Resting solidly upon a sturdy low oak side-table beside his bench sit strictly THREE brimming antique brass goblets (<=3 physical cups total on table — NEVER an arch or shelf of 9 cups behind!)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_10", "name": "圣杯十·汇海奔流", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 2, "allow_human": True,
        "scene_check": "Two joyful figures arm-in-arm in twilight meadow gazing at subtle muted-gold/cyan twilight rainbow above winding river and distant cottage; holding AT MOST 1-2 chalices (ZERO 10 floating cups).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut harmony scene matching the FIRST TWO references: "
            "Standing side-by-side arm-in-arm in a serene twilight valley overlooking a calm winding river and distant stone cottage roof, two cloaked figures raise one joyful hand toward a crisp muted antique-gold and slate-teal twilight arc spanning the dark sky. "
            "One of them lifts ONE ornate shared bronze chalice warmly in toast, with at most ONE small cup resting on a low wooden garden bench nearby (strictly <=2 physical cups total — NEVER 10 floating cups in the rainbow!)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_page", "name": "圣杯侍从·观潮使", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Cups11.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Graceful feathered-cap youth standing beside dark surf holding ONE brass chalice from which a small silver fish peeks.",
        "prompt": (
            "Use the THIRD attached 1909 Page of Cups for gentle standing pose, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A poised young page in dark lotus-patterned tunic and plumed cap stands beside gently lapping midnight shore waves, gazing calmly at ONE embossed antique brass chalice held steadily in their hand from which a small sculpted silver fish peeks out "
            "(1 cup total, clean headroom above feathered cap)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_knight", "name": "圣杯骑士·逐浪使", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Cups12.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Winged-helm knight riding pale grey horse calmly across shallow dark stream holding ONE ornate chalice forward.",
        "prompt": (
            "Use the THIRD attached 1909 Knight of Cups for composed riding posture, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A serene knight wearing dark etched armor and a winged helmet rides a stately pale grey horse pacing calmly across a shallow midnight river, "
            "extending ONE gleaming antique brass chalice steadily forward in his right hand (1 cup total, clean 10%+ headroom above winged helm)."
        ),
    },
    {
        "batch": "B3", "card_id": "cup_king", "name": "圣杯国王·渊海之主", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Cups14.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Bearded crowned King seated on stone throne amid dark ocean swells holding ONE heavy gold chalice and short scepter.",
        "prompt": (
            "Use the THIRD attached 1909 King of Cups for steady sea-throne posture, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A calm bearded King wearing dark slate-blue robes and muted gold crown sits steadfast on a massive carved stone throne rising above dark rolling ink ocean swells, "
            "holding a short scepter in one hand and ONE heavy engraved antique-gold chalice steadily in the other (1 cup total, crown well inside top margin)."
        ),
    },
    # --- Wands (10) ---
    {
        "batch": "B3", "card_id": "wand_02", "name": "权杖二·持盈", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Wands02.png",
        "min_phys": 1, "max_phys": 2, "allow_human": True,
        "scene_check": "Cloaked noble standing on dark stone battlements gazing over twilight sea, holding small globe in one hand and gripping ONE tall wooden staff planted on parapet (<=2 wands).",
        "prompt": (
            "Use the THIRD attached 1909 Two of Wands for high parapet posture, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A dignified cloaked lord stands atop a dark stone castle battlement overlooking twilight coastline and calm ocean horizon, "
            "cradling a small brass celestial globe in his right palm while gripping ONE tall sprouting wooden staff planted solidly on the stone ledge with his left hand "
            "(at most 1 extra spare staff bolted firmly to stone bracket behind, <=2 wands total, zero floating sticks)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_04", "name": "权杖四·火帐", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 3, "allow_human": True,
        "scene_check": "Two joyful celebrants beneath a rustic festive flower garland canopy supported by strictly 2-3 upright grounded wooden staffs planted in earth before distant manor.",
        "prompt": (
            "Text-staged heavy-ink dark woodcut celebration scene matching the FIRST TWO references: "
            "In a tranquil twilight meadow before a distant stone manor archway, two joyful garlanded figures raise floral wreaths in celebration beneath a rustic festive canopy draped between "
            "strictly TWO (or at most THREE) tall upright wooden staffs planted firmly into the dark earth and topped with carved leafy garlands "
            "(strictly <=3 grounded wooden poles total — NEVER 4 poles, zero floating wreaths)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_05", "name": "权杖五·乱斗", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 3, "allow_human": True,
        "scene_check": "Three rival youths sparring vigorously on rugged dark soil, each gripping ONE wooden quarterstaff in both hands (<=3 wands, zero floating sticks).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut contest scene matching the FIRST TWO references: "
            "On rugged dark rocky soil beneath twilight clouds, three energetic rival youths in muted crimson, slate, and ochre tunics spar vigorously in mock combat, "
            "each gripping strictly ONE gnarled wooden quarterstaff solidly in his hands as sparks fly where staves clash (strictly <=3 hand-held wooden staves total — NEVER 5 staves, zero floating sticks)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_07", "name": "权杖七·高地", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 3, "allow_human": True,
        "scene_check": "Resolute defender braced atop rocky high crag gripping ONE heavy wooden staff with both hands fending off AT MOST 2 opposing wooden staves gripped by shadowy challengers below (<=3 wands).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut standoff matching the FIRST TWO references: "
            "Braced boldly atop a high jagged dark crag against dramatic dusk sky, a resolute defender in dark leather-and-crimson coat swings ONE heavy rough-barked wooden battle-staff in both hands downward, "
            "defending the high ridge against AT MOST TWO opposing wooden staff shafts gripped visibly by shadowy climbers rising from the lower chasm edge "
            "(strictly <=3 hand-held wooden staves total — NEVER 6 or 7 staves, zero disembodied floating sticks)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_08", "name": "权杖八·疾行", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Swift hooded runner/courier sprinting swiftly across twilight valley gripping ONE ember-tipped messenger wooden staff forward amid straight speed lines (1 wand total, ZERO floating flying sticks).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut velocity scene matching the FIRST TWO references (ZERO floating weapons in sky!): "
            "Sprinting swiftly across a dark open hillside above a distant winding river valley, a nimble hooded courier in billowing dark-crimson cloak charges forward at full tilt, "
            "gripping strictly ONE slender ember-tipped wooden messenger staff angled sharply ahead like a speeding torch, trailed by crisp straight parallel ink speed-lines "
            "(strictly 1 held wooden staff total — NEVER draw 8 flying sticks floating across the sky!)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_09", "name": "权杖九·守望", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 2, "allow_human": True,
        "scene_check": "Battle-weary bandaged sentinel leaning watchfully on ONE scarred wooden staff beside dark stone wall with at most ONE spare wooden staff planted nearby (<=2 wands, ZERO 9-pole fence).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut vigil matching the FIRST TWO references: "
            "Standing wary night watch beside a low dark stone fortress parapet, a scarred, bandaged-brow veteran warrior wrapped in battered slate cloak grips ONE stout knotted wooden staff firmly in both hands, "
            "glancing sideways into shadowed woods with AT MOST ONE spare wooden pole leaning solidly against the stone wall behind him "
            "(strictly <=2 physical wands total — NEVER draw a fence row of 8 or 9 vertical poles!)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_10", "name": "权杖十·负重", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 3, "allow_human": True,
        "scene_check": "Weary bent traveler trudging uphill toward distant walled town clutching ONE rope-tied bundle of 2-3 heavy wooden staves in arms (<=3 staves, ZERO 10-pole bundle).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut endurance scene matching the FIRST TWO references: "
            "Bending low under heavy burden as he trudges along a dark uphill dirt road toward distant walled town silhouettes at twilight, a weary cloaked traveler hugs tightly in both arms "
            "ONE stout hemp-bound cluster of strictly THREE thick gnarled wooden staves braced against his shoulder (strictly <=3 physical staves total — never 10 sticks, clean margins all around)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_page", "name": "权杖侍从·薪火传讯", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Wands11.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Eager young desert messenger standing on dark dunes holding ONE tall sprouting wooden staff planted upright on ground.",
        "prompt": (
            "Use the THIRD attached 1909 Page of Wands for upright eager posture, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "An earnest young messenger in feathered cap and dark tunic stands alert upon twilight sand ridges, gripping ONE tall rough-barked wooden staff planted solidly on the earth with fresh attached leaf buds near its tip "
            "(1 wand total, clean 10%+ headroom above feathered cap and staff tip)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_knight", "name": "权杖骑士·奔焰突进", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Wands12.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Armored knight in plumed helm on rearing dark-chestnut horse holding ONE upright flaming wooden staff across badlands.",
        "prompt": (
            "Use the THIRD attached 1909 Knight of Wands for rearing horse charge pose, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A fearless armored knight wearing dark crimson-plumed helmet sits astride a rearing chestnut warhorse over jagged desert badlands, gripping ONE upright rough wooden staff topped with a crisp woodcut ember flame "
            "(1 wand total, full plume and hooves cleanly inside 4:3 frame)."
        ),
    },
    {
        "batch": "B3", "card_id": "wand_king", "name": "权杖国王·不动圣焰", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Wands14.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Crowned bearded King on carved stone salamander throne holding ONE tall budding wooden staff grounded on dais.",
        "prompt": (
            "Use the THIRD attached 1909 King of Wands for bold sovereign throne posture, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A commanding bearded King in dark crimson mantle and flame-crested gold crown sits boldly on a carved obsidian-and-sandstone throne etched with stone salamander motifs, "
            "gripping ONE tall living-budded wooden staff planted solidly on the stone dais beside a small perched black lizard at his boot (1 wand total, clean headroom above crown)."
        ),
    },
    # --- Coins (10) ---
    {
        "batch": "B3", "card_id": "coin_02", "name": "星币二·血铸刃", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 2, "allow_human": True,
        "scene_check": "Nimble acrobat balancing on dark seaside stones before rolling waves gripping ONE engraved gold pentacle coin in each hand (2 held coins, ZERO floating ribbon coins).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut balance scene matching the FIRST TWO references: "
            "Poised gracefully mid-step upon dark coastal rocks before rolling midnight waves and distant pitched sailing ships, a nimble tall-hatted performer in dark crimson-and-ochre tunic "
            "holds strictly ONE heavy embossed antique-gold pentacle coin firmly gripped in his left hand and ONE in his right hand as he balances smoothly "
            "(strictly 2 coins held inside his hands — ZERO floating coins in mid-air, clean headroom above hat)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_04", "name": "星币四·固守金契", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 2, "allow_human": True,
        "scene_check": "Guarded crowned miser sitting stiffly before dark city skyline hugging ONE gold pentacle coin tightly to chest, with at most ONE extra coin pressed beneath his boot (<=2 coins total).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut hoarding scene matching the FIRST TWO references: "
            "Seated stiffly upon a stone bench before a shadowed nocturnal medieval town skyline, a suspicious crowned merchant in dark robes clutches ONE large heavy engraved antique-gold pentacle coin defensively tight against his chest with both arms, "
            "while pinning AT MOST ONE extra gold coin solidly flat beneath his heavy leather boot on the stone dais (strictly <=2 physical coins total — NEVER 4 coins, zero floating coins)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_05", "name": "星币五·拾星小兆", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 0, "max_phys": 1, "allow_human": True,
        "scene_check": "Two shivering cloaked travelers trudging through dark winter snow past a warmly lit Gothic sanctuary stained-glass window with at most ONE carved stone pentacle emblem above (<=1 coin, ZERO 5 floating coins).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut hardship scene matching the FIRST TWO references: "
            "On a bitter snowy midnight street before an arched Gothic chapel stone wall, two ragged shivering travelers (one hobbling on wooden crutch wrapped in tattered shawl) trudge silently past a warmly glowing amber-and-crimson stained-glass window. "
            "Carved unobtrusively INTO the solid stone arch keystone beside the window is AT MOST ONE weathered stone pentacle medallion "
            "(strictly <=1 coin/pentacle motif total — NEVER draw 5 floating coins in the glass or air!)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_06", "name": "星币六·血偿追击", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 2, "allow_human": True,
        "scene_check": "Cloaked merchant holding poised brass balance scale in one hand while placing 1-2 antique gold coins directly into the upturned palm of a kneeling pauper (<=2 coins, ZERO floating coins).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut reckoning scene matching the FIRST TWO references: "
            "Standing on shadowy cobblestones at dusk, a stern merchant in rich muted crimson mantle holds a balanced antique brass scale in his left hand "
            "while placing strictly TWO dull gold pentacle coins directly from his right fingers into the cupped upturned hands of a kneeling ragged petitioner "
            "(strictly <=2 physical coins total touching their hands — NEVER 6 falling/floating coins!)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_07", "name": "星币七·重砝压顶", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 2, "max_phys": 3, "allow_human": True,
        "scene_check": "Weary farmer leaning chin on wooden hoe handle gazing thoughtfully at AT MOST 3 heavy brass pentacle tokens hanging naturally on a sturdy dark vine bush (<=3 coins).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut harvest scene matching the FIRST TWO references: "
            "In a quiet twilight terraced garden, a weary peasant farmer in dark tunic rests both hands and chin atop his tall planted wooden hoe handle, gazing thoughtfully at a thick dark thorny vine bush beside him. "
            "Hanging solidly nestled among the heavy wooden vine branches sit strictly THREE tarnished antique-gold pentacle medallions (strictly <=3 physical coins attached to branches — NEVER 7 coins, zero floating coins)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_09", "name": "星币九·众星齐掷", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 2, "allow_human": True,
        "scene_check": "Poised noblewoman strolling calmly through twilight vineyard manor with hooded falcon on gloved wrist, resting other hand atop 1-2 embossed gold coins set on a carved garden pedestal (<=2 coins).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut self-reliance scene matching the FIRST TWO references: "
            "Strolling serenely beside dark stone garden walls and distant manor gables, a composed noblewoman in embroidered indigo-and-ochre gown carries a hooded peregrine falcon perched calmly on her gloved left wrist. "
            "Her right hand rests lightly atop ONE heavy engraved antique-gold pentacle coin mounted squarely upon a carved stone garden plinth beside ONE spare flat gold coin "
            "(strictly <=2 grounded coins total — NEVER 9 floating/scattered coins!)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_10", "name": "星币十·苦修金律", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 0, "max_phys": 2, "allow_human": True,
        "scene_check": "Elderly robed patriarch seated peacefully beside stone courtyard archway with loyal hounds and family pair, with AT MOST 2 pentacle medallions carved into stone arch masonry (<=2 coins).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut legacy scene matching the FIRST TWO references: "
            "Beneath a grand carved dark stone courtyard archway at twilight, a silver-bearded elder in muted gold-embroidered cloak sits comfortably stroking two calm wolfhounds while a couple converses quietly beside the stone pillar. "
            "Sculpted directly INTO the carved stone archway spandrel overhead sit AT MOST TWO weathered stone pentacle relief medallions as solid architecture "
            "(strictly <=2 medallions total — NEVER 10 floating coins!)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_page", "name": "星币侍从·典当契书", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": None,
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Studious youth standing in quiet twilight meadow cradling ONE heavy embossed gold pentacle coin solidly in both cupped palms (ZERO hovering gap).",
        "prompt": (
            "Text-staged heavy-ink dark woodcut study scene matching the FIRST TWO references: "
            "Standing in a shadowed quiet twilight meadow before distant rolling ridges, an absorbed young scholar in dark plumed beret and slate tunic tilts his head in rapt focus, "
            "cradling ONE heavy embossed antique-gold pentacle coin resting SOLIDLY inside both cupped upturned palms (1 coin total, held cleanly in his hands — ZERO levitating gap!)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_knight", "name": "星币骑士·吉兆巡礼", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Pents12.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Dark-armored knight astride sturdy black draft horse paused by furrowed twilight field holding ONE heavy gold pentacle coin firmly in gloved hand.",
        "prompt": (
            "Use the THIRD attached 1909 Knight of Pentacles for steady paused equestrian stance, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A resolute knight in dark plate armor and oak-leaf crested helm sits atop a heavy black plow-horse paused beside plowed twilight furrows, "
            "steadying ONE thick engraved antique-gold pentacle coin firmly inside his armored gauntlet (1 coin total, clean headroom above crest)."
        ),
    },
    {
        "batch": "B3", "card_id": "coin_queen", "name": "星币王后·血金王座", "category": "public_woodcut",
        "style_refs": [SW3_REF, SW6_REF], "extra_ref": RWS_RAW / "Pents13.png",
        "min_phys": 1, "max_phys": 1, "allow_human": True,
        "scene_check": "Warm serene Queen on rose-carved stone throne in dark garden cradling ONE large antique-gold pentacle coin steadily on her lap with both hands.",
        "prompt": (
            "Use the THIRD attached 1909 Queen of Pentacles for serene enthroned profile, in the EXACT bold dark woodcut style of the FIRST TWO references: "
            "A graceful crowned Queen in muted crimson-and-ivory mantle sits calmly upon a rose-and-hare carved stone throne tucked amidst shadowed dark rose arches, "
            "cradling ONE heavy engraved antique-gold pentacle coin steadily with both hands resting on her lap (1 coin total, full crown inside 10%+ headroom)."
        ),
    },
]

# =====================================================================
# B4: Remaining 14 Tabletop Special Cards (12 Char Rares + 2 Legends)
# =====================================================================
B4_JOBS: list[dict] = [
    {
        "batch": "B4", "card_id": "chatgpt_c14", "name": "四象天幕", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["chatgpt"], "allow_human": True,
        "scene_check": "Matches ref_gpt: white wavy hair + ahoge, 2 curved white dragon horns, elf ears, white Chinese-knot hairpin on HER left, lilac eyes, white Chinese gown + detached sleeves, white dragon wings, cloud puff spirit, conjuring 4-element tarot astrolabe curtain; >=60% bust framing with full headroom.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist heroic ultimate-skill painting of the EXACT girl from the attached character reference sheet, matched with 100% anatomical fidelity: "
            "1) Long wavy silver-white hair with small top ahoge strand, lilac eyes, pointed elf ears, TWO curved segmented white dragon horns, and her white-and-gold Chinese-knot tassel hairpin pinned on HER LEFT side (viewer's right); "
            "2) High-collar sleeveless white Chinese fantasy gown with cloud-cut neckline, flowing sheer white detached sleeves, graceful translucent-ivory dragon wings behind shoulders, and her cute rounded sky-blue cloud spirit mascot (2 dark-blue oval eyes) floating faithfully beside her shoulder; "
            "3) Raising both graceful hands to unfurl a luminous celestial golden four-element tarot astrolabe canopy glowing with tiny radiant emblems of wind, fire, water, and earth across a deep #090a10 starry void. "
            "Frame chest-up occupying >=60% canvas while leaving 12% dark headroom above BOTH horn tips, ahoge, and wing curves!"
        ),
    },
    {
        "batch": "B4", "card_id": "claude_c14", "name": "万象归潮", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["claude"], "allow_human": True,
        "scene_check": "Matches ref_claude: copper-orange wavy hair, amber eyes, orange sunburst clip + black/white ribbons on HER left, ruffled white blouse + black ribbon cravat + sunburst brooch + brown corset, raising golden sunburst spell-staff amidst surging silver moonlit tide & warm golden flames.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached character reference sheet, matched with 100% fidelity: "
            "1) Long wavy warm copper-orange hair, gentle warm amber-gold eyes, wearing her orange sunburst-daisy floral hairclip with black-and-white ribbons on HER LEFT side (viewer's right); "
            "2) Crisp white ruffled Victorian high-collar blouse, black ribbon tie, orange sunburst collar brooch, and dark-brown tailored corset; "
            "3) Raising one delicate antique-gold sunburst spell-wand amidst a luminous full moon behind her as swirling silver-cyan lunar ocean tides and warm golden-amber flames merge harmoniously across a cosmic #090a10 night sky. "
            "Frame chest-up occupying >=60% canvas with 12% headroom above her crown!"
        ),
    },
    {
        "batch": "B4", "card_id": "deepseek_c14", "name": "星河循环", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["deepseek"], "allow_human": True,
        "scene_check": "Matches ref_deepseek_mini: compact whale-maid with cobalt-cyan wavy hair, ahoge, navy whale-fin ears + cyan bow, white frilled headband, sapphire eyes, dark-navy maid dress + white apron with navy whale emblem, forked whale tail, pouring twin starlight chalices into coin/star river.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT compact whale-maid girl from the attached reference sheet: "
            "1) Cobalt-to-cyan wavy hair with top curved ahoge, sparkling sapphire eyes, twin dark-navy whale-fin ears with cyan ribbon bow, white ruffled maid headband; "
            "2) Fitted dark-navy collared maid dress, white ruffled bib apron with dark-navy spouting-whale emblem at center chest, white lace cuffs, and dark-navy forked whale tail visible behind her with bright turquoise rim light; "
            "3) Joyfully tilting two glowing sapphire-and-gold celestial chalices to pour twin streams of luminous liquid starlight and shimmering golden star-coins circulating in an endless cosmic orbit behind her against #090a10 void. "
            "Frame >=60% canvas with 12% clean headroom above ahoge!"
        ),
    },
    {
        "batch": "B4", "card_id": "gemini_c14", "name": "双星合璧", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["gemini"], "allow_human": True,
        "scene_check": "Matches ref_gemini: blue-violet-to-pink gradient wavy hair + twin buns + ahoge + furry indigo cat ears (pink inside), 4-point star clip on HER left, STRICT heterochromia (magenta-pink eye on viewer's LEFT, amber-gold eye on viewer's RIGHT), navy/violet star dress, weaving pink wind & cyan water ribbons into luminous upright halo.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached reference sheet: "
            "1) Blue-violet-to-rose-pink gradient wavy hair with TWO high rounded space buns, top ahoge tuft, furry dark-indigo cat ears (soft pink inside), and large iridescent 4-point star clip on HER LEFT side (viewer's right); "
            "2) CRITICAL STRICT HETEROCHROMIA: her RIGHT eye (viewer's LEFT side) is vibrant MAGENTA-PINK, while her LEFT eye (viewer's RIGHT side) is bright AMBER-GOLD; "
            "3) Navy, white, and violet star-trimmed dress with wide sleeves and curving gradient cat tail, clasping hands gracefully to weave luminous rose-pink wind ribbons and icy-cyan water ribbons into a radiant upright twin-star halo across #090a10 cosmos. "
            "Keep >=60% bust framing with 12% headroom above BOTH cat ears and ahoge!"
        ),
    },
    {
        "batch": "B4", "card_id": "glm_c08", "name": "终审判决", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["glm"], "allow_human": True,
        "scene_check": "Matches ref_glm: long straight jet-black hair, cool slate eyes, black-and-white fox/wolf ears + white maid headband with pushed-up sleeping eye-mask, Z-badge bow & twin silver bells on HER left, white/black Gothic Victorian dress, holding open black Z-codex & glowing twin justice scales/blades.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached character reference sheet, matched with 100% fidelity: "
            "1) Long straight jet-black hair with subtle cool slate-blue under-highlights, poised slate-lavender eyes (face completely uncovered!), black-and-white fluffy wolf/fox ears flanking a frilled black-and-white headband carrying her pushed-up black sleeping eye-mask on top, and her white/black 'Z' emblem ribbon with twin silver bells on HER LEFT side (viewer's right); "
            "2) Crisp white ruffled Gothic Victorian blouse, black ribbon tie with 'Z' badge, black-trimmed sleeves, cradling her thick black leather hardcover 'Z' law codex in one arm while conjuring gleaming luminous silver justice balance scales and crisp radiant arbitration blades across #090a10 cosmic backdrop. "
            "Frame chest-up occupying >=60% canvas with 12% headroom above BOTH furry ears and headband!"
        ),
    },
    {
        "batch": "B4", "card_id": "glm_c14", "name": "法典终校", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["glm"], "allow_human": True,
        "scene_check": "Matches ref_glm: straight jet-black hair, black/white wolf/fox ears + white maid headband with pushed-up eye-mask, Z-badge & twin silver bells on HER left, closing black Z-codex as golden measurement ticks & luminous calibration swords rain down.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached reference sheet: "
            "1) Long straight jet-black hair, serene slate-lavender eyes, black-and-white wolf/fox ears, white/black ruffled headband with pushed-up sleeping mask on crown, 'Z' ribbon & twin silver bells on HER LEFT side (viewer's right); "
            "2) White ruffled Gothic Victorian dress with black 'Z' cravat and corseted black-white skirt trim, snapping shut her heavy black-and-silver 'Z'-clasped law codex in both hands as glowing golden ruler ticks and crystalline cyan-silver verdict blades cascade dramatically through the starry #090a10 void. "
            "Frame >=60% bust with 12% headroom above BOTH ears!"
        ),
    },
    {
        "batch": "B4", "card_id": "grok_c08", "name": "魔鬼终约", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["grok"], "allow_human": True,
        "scene_check": "Matches ref_grok: golden-blonde voluminous twin-tails with black ribbons & bat-wing clips, small black-gold ring-slash crown + ahoge, elf ears, blue eyes & cute fang smile, red-collared black gothic dress, swinging huge black-gold X-framed double-headed battleaxe to shatter glowing devil-contract chains.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist heroic ultimate-skill illustration of the EXACT girl from the attached reference sheet, matched with 100% fidelity: "
            "1) Golden-blonde voluminous twin-tails tied with black bows and bat-wing hairclips, curved blonde ahoge, small black-and-gold ring-slash crown-tiara, pointed elf ears, vibrant sapphire-blue eyes, and confident cute fang smirk; "
            "2) High crimson-lined collar on her black-and-gold gothic lace dress adorned with ring-slash 'Ø' clasps; "
            "3) Dynamically wielding her signature massive black-and-gold X-framed double-headed battleaxe to cleave through glowing crimson-gold demon contract parchment ribbons and shattered fiery chains in a #090a10 midnight sparks storm. "
            "Pull framing cleanly so >=60% bust is crisp while keeping ahoge, crown, twin-tails, and axe head completely inside 4:3!"
        ),
    },
    {
        "batch": "B4", "card_id": "grok_c14", "name": "乱世掀桌", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["grok"], "allow_human": True,
        "scene_check": "Matches ref_grok: golden twin-tails + black bows + bat-wing clips + small gold-black crown + ahoge, blue eyes + fang grin, black/crimson gothic dress, resting huge black-gold X-battleaxe over shoulder while kicking/overturning cosmic tarot table as glowing cards & gold coins scatter upward.",
        "prompt": (
            "Native 4:3 upper-body / three-quarter dynamic ultimate-skill illustration of the EXACT girl from the attached reference sheet: "
            "1) Golden-blonde twin-tails, black bows and bat-wing clips, ahoge, small black-gold ring-slash crown, elf ears, bright blue eyes, exuberant fang grin; "
            "2) Crimson-lined high-collar black gothic dress, bracing her massive black-and-gold X-framed double-headed battleaxe boldly across one shoulder while tipping over a corner of an ornate dark tarot card table in front of her, sending shimmering golden tarot cards and radiant gold coins flying wildly into a #090a10 starry sparks backdrop. "
            "Ensure face/torso stay >=55-60% readable and keep axe tip, twin-tails, and crown 100% inside 10%+ headroom!"
        ),
    },
    {
        "batch": "B4", "card_id": "kimi_c08", "name": "苍蓝月蚀", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["kimi"], "allow_human": True,
        "scene_check": "Matches ref_kimi: silver-white wavy hair with pale sky-blue inner streaks, soft lavender-grey eyes, white ruffled headband with silver crescent-moon rainbow prism & K dark bow + music note on HER left, white ruffled collar with dark K bow, dark navy starry music-score mantle/dress, summoning luminous azure tidal waves before deep-blue lunar eclipse.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached character reference sheet, matched with 100% fidelity: "
            "1) Long flowing silver-white hair with soft ice-blue inner streaks, calm pale lavender-grey eyes, crisp white ruffled headband adorned on HER LEFT side (viewer's right) with her silver crescent-moon and rainbow-beam prism hairclip plus dark navy 'K' bow and music-note charm; "
            "2) White ruffled Victorian blouse with dark navy 'K' bow tie, navy corset with silver buttons, and starry dark-navy capelet printed with delicate music staves and crescent moons; "
            "3) Raising one delicate hand before a dramatic glowing sapphire-ringed total lunar eclipse against #090a10 cosmos as luminous azure-silver ocean waves surge outward around her. "
            "Frame >=60% bust with 12% clean headroom above headband and prism!"
        ),
    },
    {
        "batch": "B4", "card_id": "kimi_c14", "name": "渊海归寂", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["kimi"], "allow_human": True,
        "scene_check": "Matches ref_kimi: silver-white hair with sky-blue inner streaks, lavender-grey eyes, white ruffled headband with crescent rainbow prism & K bow on HER left, navy starry music-score mantle/corset + silver flute, serene underwater/starry abyss as calm luminous moonlit waves settle into mirror stillness.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached reference sheet: "
            "1) Long silver-white hair drifting weightlessly with pale blue inner strands, serene pale lavender eyes, white ruffled headband with crescent-moon rainbow prism and 'K' ribbon + music charm on HER LEFT side (viewer's right); "
            "2) White ruffled collar with dark 'K' ribbon tie, silver-buttoned navy corset, starry musical-staff navy mantle and silver flute resting near her waist; "
            "3) Immersed in tranquil deep-sapphire abyssal starlight as gentle silver water ribbons, pale musical notes, and clear moonlight beams settle into mirror-calm radiance over #090a10 depths. "
            "Frame >=60% bust with 12% headroom above headband!"
        ),
    },
    {
        "batch": "B4", "card_id": "qwen_c08", "name": "天旋地转", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["qwen"], "allow_human": True,
        "scene_check": "Matches ref_qwen: periwinkle-lavender wavy hair + side braid over HER left shoulder, violet eyes, dark navy-white beret with 3-petal swirl emblem on HER right side, Chinese white-and-cobalt dress + navy gold-trimmed shawl, holding ornate blue-gold folding fan spinning giant golden Wheel of Fortune astrolabe.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached character reference sheet, matched with 100% fidelity: "
            "1) Soft periwinkle-lavender wavy hair with a woven side braid draped forward over HER LEFT shoulder (viewer's right), bright violet eyes, wearing her dark-navy and white beret cap emblazoned with the glowing 3-petal swirl emblem on HER RIGHT side (viewer's left); "
            "2) High-collar white-and-cobalt Chinese fantasy gown with cloud embroidery, wrapped in her wide dark-navy gold-trimmed shawl; "
            "3) Gracefully holding her ornate indigo-and-gold Chinese folding fan with tassel to point at a magnificent spinning golden-bronze Wheel of Fortune astrolabe glowing behind her in #090a10 cosmic starlight. "
            "Frame >=60% bust with 12% headroom above beret cap!"
        ),
    },
    {
        "batch": "B4", "card_id": "qwen_c14", "name": "四象归元", "category": "anime_ult",
        "style_refs": [], "extra_ref": CHAR_REFS["qwen"], "allow_human": True,
        "scene_check": "Matches ref_qwen: periwinkle-lavender hair + side braid over HER left shoulder, violet eyes, navy-white beret with 3-petal swirl emblem on HER right, Chinese white/cobalt gown + navy gold-trimmed shawl, unfurling blue-gold folding fan to harmonize 4-colored elemental star-rings & ancient bronze wheel.",
        "prompt": (
            "Native 4:3 chest-up / upper-waist luminous anime ultimate-skill illustration of the EXACT girl from the attached reference sheet: "
            "1) Periwinkle-lavender wavy hair with front side braid over HER LEFT shoulder (viewer's right), luminous violet eyes, dark navy/white beret cap with 3-petal swirl emblem on HER RIGHT side (viewer's left); "
            "2) Chinese white-and-cobalt cloud-embroidered dress and wide gold-trimmed dark-navy shawl, gracefully unfurling her blue-and-gold folding fan before her chest; "
            "3) Orchestrating four concentric elemental starlight rings (cyan wind, crimson fire, sapphire water, amber earth) resonating smoothly around an antique bronze astrolabe wheel in #090a10 midnight cosmos. "
            "Frame >=60% bust with 12% headroom above beret cap!"
        ),
    },
    {
        "batch": "B4", "card_id": "legend_emperor", "name": "皇帝·正位", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "04_Emperor.png", "allow_human": True,
        "scene_check": "Luminous vibrant anime fantasy conversion of The Emperor: regal golden-crowned silver-bearded sovereign in crimson-gold mantle seated on red-obsidian ram-head throne holding golden ankh scepter & orb before glowing dusk peaks; NO IV / text.",
        "prompt": (
            "Reimagine the attached 1909 Emperor card 100% into vibrant modern luminous anime fantasy card art (STRICTLY NO sepia monochrome wash, NO IV numeral, NO title text): "
            "A majestic silver-bearded sovereign wearing a radiant golden crown, steel battle-armor, and richly draped crimson-and-gold royal cloak sits imposing and steadfast upon a massive carved obsidian-and-red-granite throne sculpted with horned ram heads, "
            "holding a glowing golden ankh scepter in his right hand and an embossed golden orb in his left hand before towering amber-lit mountain crags under a dramatic dusk-indigo sky. "
            "Add only whisper-thin antique-gold Art Nouveau corner filigree strictly inside the extreme outer 4% corners. Leave 12% sky headroom above his crown!"
        ),
    },
    {
        "batch": "B4", "card_id": "legend_tower", "name": "高塔·正位", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "16_Tower.png", "allow_human": True,
        "scene_check": "Luminous dramatic anime fantasy conversion of The Tower: jagged stone spire atop stormy peak struck by blinding golden-violet cosmic lightning shattering its golden crown into glowing starlight embers; NO XVI / gore / text.",
        "prompt": (
            "Reimagine the attached 1909 Tower card 100% into breathtaking vibrant luminous anime fantasy card art (STRICTLY NO sepia paper print, NO XVI numeral, NO text, NO gore): "
            "Standing dramatically atop a jagged obsidian mountain cliff amid swirling indigo storm clouds, a tall medieval stone fortress tower is struck sharply at its summit by a blinding golden-violet celestial lightning bolt, "
            "blasting its heavy golden crown cleanly aloft amid radiant sparks, luminous blue-gold arcane flames, and drifting golden embers (show only distant silhouetted falling cloaked figures or dramatic shattered stone sparks—zero gore). "
            "Add whisper-thin antique-gold Art Nouveau corner filigree strictly in the extreme 4% corners. Frame wide enough so the flying golden crown and lightning bolt remain cleanly inside 4:3 margins!"
        ),
    },
]


# =====================================================================
# B5-B7: 89 Character Commons + B8: 4 Old v4 Regens (ALL pure artifact totems, ZERO humans!)
# =====================================================================
CHAR_COMMON_PROMPTS: dict[str, str] = {
    # ChatGPT (11 in B5-B7 + c01 in B8)
    "chatgpt_c01": "Glowing crimson-gold six-petal Chinese-knot sigil hovering directly over the crystal finial of a dark-brass '>' rune spell-staff resting diagonally across carved blue-cloud basalt altar stone.",
    "chatgpt_c02": "Sleek brass-and-ivory spell wand etched with a glowing '>' command rune beside an embossed six-petal golden knot seal releasing a tight volley of radiant golden starlight arrows across dark velvet table.",
    "chatgpt_c03": "Translucent sapphire-blue cloud-shaped glass alchemical vessel resting beside an ornate golden six-petal Chinese-knot bronze buckler emitting a crisp curved geometric starlight barrier arc.",
    "chatgpt_c04": "Pair of sculptural ivory-and-gold curved dragon-horn relic candelabra mounted on dark obsidian stand, launching glowing amber star-fire orbs along carved '>' brass rune channels.",
    "chatgpt_c05": "Engraved obsidian tarot table centerpiece ringed by sculptural pale-blue stylized cloud-stone guardians and centered with a glowing six-petal golden knot shield medallion.",
    "chatgpt_c06": "Two interlocking translucent cobalt-and-gold glass astrolabe rings balanced on a carved brass cradle beside a '>' rune wand pulsing with twin golden energy spheres.",
    "chatgpt_c07": "Sculpted white-ivory mechanical dragon-wing relic emblem unfurled symmetrically above an antique '>' brass wand, showering crisp straight golden starlight sparks over dark stone.",
    "chatgpt_c09": "Compact lapis-blue cloud-shaped brass-locked divination chest resting slightly ajar on dark desk, revealing glowing golden corner edge of a tarot card and six-petal seal inside.",
    "chatgpt_c10": "Ornate wax-sealed brass magic wand etched with '>' rune resting beside a tumbling embossed gold pentacle coin spinning off crisp sparks above dark oak tabletop.",
    "chatgpt_c11": "Slender '>' brass tuning-wand tipping four tiny crystal vials of wind, fire, water, and earth star-sand gently over a dark inverted tarot card carved on slate slab.",
    "chatgpt_c12": "Pair of sculpted ivory-silver dragon-wing blades slicing cleanly through a dark shadowed curtain emblem on an altar table beside two gleaming gold coins and a '>' rune seal.",
    "chatgpt_c13": "Plush cobalt-blue silk pouch shaped like an abstract cloud emblem, mouth untied on dark velvet table spilling two embossed gold pentacle coins and three crisp gold-edged tarot cards.",

    # Claude (11 in B5-B7; c01 done in B1)
    "claude_c02": "Gold-ferruled oak spell staff striking firmly against a heavy copper-clasped brown leather hardcover grimoire embossed with an orange sunburst emblem, releasing a warm amber flame arc.",
    "claude_c03": "Woven amber-and-gold silk ribbon wrapped neatly around a notched broken steel blade resting quietly beside a small orange sunburst wax-sealed parchment amulet on dark wood.",
    "claude_c04": "Brass-tipped mahogany wand crowned at its tip with a dense glowing sunset-amber fire orb beside a closed copper-bound sunburst tome and molten amber wax seal.",
    "claude_c05": "Warm wrought-iron hearth buckler glowing with an embossed orange sunburst crest rebounding into a towering straight-hatched curtain of copper-amber woodcut fire.",
    "claude_c06": "Heavy brown copper-clasped grimoire lying open flat on dark oak lectern, flanked calmly by four lit brass vigil taper candles and a feather quill.",
    "claude_c07": "Oversized illuminated parchment scroll unfurling across an obsidian lectern stamped with orange sunburst wax seals as crisp golden ember droplets rain cleanly downward.",
    "claude_c09": "Warm antique bronze sunburst lantern standing beside a calm dark stone basin of still water, casting two concentric silver-blue ripple rings across the surface.",
    "claude_c10": "Engraved brass sunburst wand resting diagonally across a carved sea-wave basalt pedestal laced with warm amber firelight ribbon and copper talisman.",
    "claude_c11": "Heavy forged-copper apothecary balance scale resting steady on dark oak table, balancing one silver water chalice on its left pan and one glowing ember-tipped wand on its right pan.",
    "claude_c12": "Open copper-clasped grimoire on dark altar emitting smooth luminous pale-gold protective wave arcs etched with calm sunburst runes.",
    "claude_c13": "Antique bronze chalice filled with clear still water sitting before a dark stone hearth grate, its surface reflecting crisp warm orange-gold sunburst embers beside a quill and sealed book.",

    # DeepSeek (11 in B5-B7 + c01 in B8)
    "deepseek_c01": "Sculpted dark-navy and silver forked whale-tail bronze relic crest breaching upward out of nocturnal ink-carved ocean swells, scattering crisp pale-cyan starlight droplets.",
    "deepseek_c02": "Ornate antique brass whale-tail mariner's compass cradling a single luminous clear sapphire waterdrop crystal on its dial, sending calm cyan ripple rings across dark stone.",
    "deepseek_c03": "Ceremonial crystal-headed mop-staff tied with crisp navy-and-white silk ribbons leaning across carved ocean-wave altar stone, splashing clear silver-cyan droplets onto dark slate.",
    "deepseek_c04": "Engraved silver Victorian tea tray bearing a small cobalt-and-gold spouting-whale crest chalice pouring bright starlight water steadily onto dark table.",
    "deepseek_c05": "Three crisp gold-rimmed tarot cards neatly stacked beside a small brass whale-emblem paperweight and coiled navy-white sailor ribbon over swirling deep-sea woodcut border.",
    "deepseek_c06": "Single faceted sapphire waterdrop plummeting into a still dark obsidian basin, bursting into sharp concentric silver-cyan whale-fin ripple blades.",
    "deepseek_c07": "Double-ringed antique brass celestial astrolabe gimbal cradling an upright silver chalice in its center, circulating endless glowing cyan water arcs between two small tarot cards.",
    "deepseek_c09": "Folded navy-and-white wave-embroidered cloth resting beside a polished golden whale-engraved bronze scrying mirror reflecting crisp silver starlight card corners.",
    "deepseek_c10": "Ornately carved brass whale-fin water siphon nozzle projecting a clean jet of foaming cyan spray carrying one gleaming gold pentacle coin toward a cracked dark slate slab.",
    "deepseek_c11": "Carved white-marble and navy-bronze wishing fountain basin etched with spouting-whale reliefs, ripples brightening cleanly where a single gold pentacle coin drops inside.",
    "deepseek_c12": "Delicate embossed silver apothecary syrup ladle poised over a small bronze whale-crest balance scale guiding shining blue droplets toward two stacked gold pentacle coins.",
    "deepseek_c13": "Heavy bronze forked whale-tail ceremonial mallet resting atop dark sea stone beside swirling golden star-sand and bright indigo ocean spray.",

    # Gemini (11 in B5-B7; c01 done in B1)
    "gemini_c02": "Sleek faceted indigo-and-pink prism astrolabe inlaid with twin rose-magenta and amber-gold gems wrapped in flowing dual-colored silk ribbons above dark slate.",
    "gemini_c03": "Strictly TWO slender twin dueling rapiers inlaid with rose-gold and icy-silver filigree crossed briskly over a dark carved obsidian wind-crest stone.",
    "gemini_c04": "Shattered iridescent four-point crystal prism resting on dark stone, casting three crisp straight rose-pink and violet light-blade beams outward.",
    "gemini_c05": "Double-sided ornate silver-and-violet hand mirror standing upright on dark obsidian stand beside one gleaming silver stiletto reflecting cold ice-blue light.",
    "gemini_c06": "Pair of asymmetrical twin daggers — left hilt inset with vibrant magenta-pink gem, right hilt inset with bright amber-gold gem — resting diagonally across a split four-point star emblem.",
    "gemini_c07": "Slender ceremonial sword hilt wrapped cleanly in two taut glowing rose-pink and amber-gold celestial lute strings mounted across a brass star astrolabe frame.",
    "gemini_c09": "Curved cold-steel sabre resting across a dark rippled stone water trough, casting crisp straight wind-and-water droplet hatches and twin-star pendulum chime.",
    "gemini_c10": "Faceted twin-star crystal prism sitting on dark altar between two face-down tarot cards — one fading quietly into dusk mist, one gleaming with gold ink edges.",
    "gemini_c11": "Engraved silver mirror-rimmed shield reflecting both a wind-sword and water-chalice emblem inside an ornate twin-star brass frame.",
    "gemini_c12": "Pair of curved twin crescent scimitars poised gracefully in symmetrical circle over a glowing upright bronze alchemical seal inlaid with pink and gold gems.",
    "gemini_c13": "Intricate golden celestial astrolabe balance scale holding one silver short-sword on its left pan and one brass chalice on its right pan above crossed twin-star ribbons.",

    # GLM (all 12 in B5-B7)
    "glm_c01": "Thick black-and-white hardcover codex stamped with a crisp white 'Z' seal lying open on dark obsidian desk, projecting a subtle silver balance-scale diagram above.",
    "glm_c02": "Precision graduated obsidian-and-silver measurement ruler embossed with a 'Z' emblem resting cleanly diagonally across cracked dark parchment and an iron scale weight.",
    "glm_c03": "Tailored black-and-gold leather archive portfolio box tied with crisp black-and-white 'Z' ribbons beside neatly stacked sealed legal parchment dossiers.",
    "glm_c04": "Sleek black-and-crimson calligraphy fountain pen poised over an open 'Z'-crested law ledger scoring sharp glowing vermilion annotation ticks.",
    "glm_c05": "Strictly THREE sleek steel sword-shaped bookmarkers tied with monochrome 'Z'-crested silk tassels arranged neatly across an open dark law ledger.",
    "glm_c06": "Slender obsidian rapier threaded neatly through a dark iron chain alongside punched 'Z'-crested parchment indictment sheets on stone table.",
    "glm_c07": "Heavy gold-stitched black leather legal compendium standing upright between monochrome obsidian bookends, pages gently fanned showing crisp geometric scales.",
    "glm_c09": "Locked ebony-and-silver confidential archive casket bound in black-white ribbon and stamped with a solid crimson 'Z' wax seal.",
    "glm_c10": "One pristine pure-white steel stiletto blade poised steadily beside heavy engraved brass balance weights on a dark iron judicial scale.",
    "glm_c11": "Open black-and-white 'Z' codex bookmarked cleanly by four distinct colored silk ribbons (cyan, crimson, blue, gold) resting flat on dark stone lectern.",
    "glm_c12": "Open parchment statute sheet marked with crisp red-ink corrections aligning smoothly beside a precision brass iron balance scale and 'Z' ribbon.",
    "glm_c13": "Heavy black-iron judicial balance scale standing solidly on carved dark stone, holding a small brass astrolabe on one tray and an upright silver dagger beside a 'Z' seal on the other.",

    # Grok (11 in B5-B7 + c01 in B8)
    "grok_c01": "Monumental black-and-gold X-framed double-headed devil battleaxe planted solidly into cracked dark altar stone amid crimson embers and snapped iron links.",
    "grok_c02": "Cracked black-and-gold circular 'Ø' ring-slash talisman amulet resting on jagged dark iron chains atop a scorched crimson-waxed parchment contract.",
    "grok_c03": "Heavy serrated crimson-glowing iron chains coiled tightly around the haft of a dark black-and-gold X-framed double battleaxe resting on dark basalt.",
    "grok_c04": "Stack of heavy crimson-and-gold 'Ø' gambling chips beside a charred parchment promissory note stamped with a fierce crimson-gold claw seal.",
    "grok_c05": "Pair of sculpted dark iron-and-crimson bat-wing shield plates clasped shut together over a glowing 'Ø' ring-slash emblem on obsidian stand.",
    "grok_c06": "Heavy black-and-gold X-framed battleaxe blade resting over a cleanly cleaved blank tarot card and torn parchment contract smoking with black-crimson embers.",
    "grok_c07": "Dark gothic lace-draped banquet corner littered with tumbled gold 'Ø' coins, an overturned brass goblet, and sculptural iron bat-wing candelabra.",
    "grok_c09": "Heavy black-and-gold X-framed battleaxe surrounded by two crisp crossing crimson-black wind-slash engraving arcs and trailing heavy iron chains.",
    "grok_c10": "Fractured gold 'Ø' pentacle coin split cleanly against the sharp edge of an obsidian X-framed battleaxe sending pale-cyan wind sparks outward.",
    "grok_c11": "Shadowed crimson-trimmed velvet satchel tipped open beside rusted chains and two gold-rimmed tarot cards illuminated on dark table.",
    "grok_c12": "Heavy black-and-gold X-framed battleaxe casting four crisp overlapping geometric afterimage slash-lines shattering dark iron links over obsidian stone.",
    "grok_c13": "Open dark crimson-and-black velvet loot pouch spilling gleaming gold 'Ø' coins alongside one borrowed silver-edged short dagger resting on stone.",

    # Kimi (11 in B5-B7 + c01 in B8)
    "kimi_c01": "Calm midnight lake ripple concentric rings beneath a crisp silver crescent moon, centering an engraved antique silver 'K' medallion and dark triangular prism on smooth wet rock.",
    "kimi_c02": "Folded deep-navy velvet mantle hemmed with crisp white-and-black piano-key embroidery draped gracefully over an obsidian crescent stand beside a dark triangular glass prism.",
    "kimi_c03": "Engraved silver concert flute resting across dark musical-score parchment beside a triangular obsidian prism and swirling deep-sea silver water crests.",
    "kimi_c04": "Slender silver crescent ornament suspended above an antique silver chalice catching one luminous falling waterdrop, resting beside a dark 'K'-stamped bronze seal.",
    "kimi_c05": "Spiral deep-sea nautilus conch shell resting on dark wet slate stone gently breathing pale silver-cyan mist around a silver flute and 'K' ribbon bookmark.",
    "kimi_c06": "Twin overlapping silver crescent-and-full moon brass astrolabe standing above cresting nocturnal ink ocean waves beside a triangular obsidian glass prism.",
    "kimi_c07": "Deep-indigo circular moon-phase tidal astrolabe inlaid with ivory piano-key border notches and a central silver 'K' seal on dark stone.",
    "kimi_c09": "Mirror-still dark obsidian lake basin reflecting a crisp pale crescent moon above a partially submerged gleaming silver blade edge and silver flute.",
    "kimi_c10": "Antique silver-rimmed scrying water basin reflecting overlapping celestial moon phases and crisp constellations beside a dark triangular prism and 'K' medal.",
    "kimi_c11": "Carved silver crescent chalice overflowing gently with tranquil clear spring water over dark wet harbor stone beside a silver flute and 'K' wax-sealed chart.",
    "kimi_c12": "Curved crescent-moon silver wave-blade resting across an open musical staff manuscript beside a dark obsidian prism on midnight altar.",
    "kimi_c13": "Luminous engraved silver full-moon disc parting straight dark mist lines, revealing a delicate glowing 'K' star emblem inside a triangular prism frame.",

    # Qwen (11 in B5-B7; c01 done in B1)
    "qwen_c02": "Engraved antique brass Chinese feng-shui compass dial inlaid with a three-petal swirl medallion resting beside three dull square-hole bronze coins on dark lacquer.",
    "qwen_c03": "Strictly THREE antique bronze square-hole coins bound neatly with crimson silk cord resting over dark navy divination velvet beside carved bronze counting rods.",
    "qwen_c04": "Folded indigo-and-gold cloud-embroidered ceremonial silk cloth beside carved bronze divination counting rods, three-petal clasp, and three gleaming square-hole coins.",
    "qwen_c05": "Half-opened indigo-and-gold sandalwood folding fan resting on dark lacquer with one antique brass coin hanging from its three-petal silk tassel.",
    "qwen_c06": "Ornate antique-brass eight-spoked Wheel of Fortune astrolabe standing upright on dark stand, radiating gold coin rays beside a folded indigo silk fan.",
    "qwen_c07": "Unfurled indigo-and-gold sandalwood folding fan with three-petal bronze pin gently stirring crisp gold star-sand swirls across dark carved stone table.",
    "qwen_c09": "Folded indigo-gold silk fan resting beside a tranquil dark ceramic water bowl floating one engraved antique brass coin atop gentle ripples.",
    "qwen_c10": "Two crisp gold-edged tarot cards poised cleanly mid-flip over dark velvet cloth marked with a three-petal bronze seal and paired brass counting rods.",
    "qwen_c11": "Open silver-and-indigo silk folding fan propped beside a four-gem bronze stamp seal and scattered brass counting rods on obsidian tray.",
    "qwen_c12": "Fully opened indigo-gold folding fan showing eight radiating star segments behind a small dark bronze mirror reflecting a chalice and pentacle emblem.",
    "qwen_c13": "Circular antique bronze destiny wheel resting beside a calm dark stone chalice bowl reflecting golden star-coins and indigo silk fan.",
}

# =====================================================================
# B8 Part 1: 21 Misc Cards (Woodcut A-Tier, ZERO living humans)
# =====================================================================
MISC_JOBS: list[dict] = [
    {"batch": "B8", "card_id": "basic_sword_strike", "name": "宝剑斩击", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE single-handed straight steel broadsword slashing cleanly diagonally across dark stone air with crisp straight wind lines.",
     "prompt": "Pure dark woodcut weapon emblem strictly matching the FIRST TWO references (NO humans, NO hands): ONE clean steel straight broadsword angled diagonally across dark #090a10 storm slate, cutting crisp pale-cyan parallel wind-carved streaks."},
    {"batch": "B8", "card_id": "basic_wand_strike", "name": "权杖击", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE rough-barked wooden fire wand planted upright on dark stone, tip kindling a clean warm amber flame.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans, NO hands): ONE gnarled antique oak fire-wand resting firmly upright against dark basalt stone, its tip lit with a crisp warm amber-gold woodcut ember flame."},
    {"batch": "B8", "card_id": "basic_cup_guard", "name": "圣杯守护", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE engraved bronze chalice sitting firmly on dark stone beneath a protective curved silver-blue water arc.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans, NO hands): ONE clean antique copper-and-silver chalice standing solidly on dark stone altar, rimmed above by a crisp curved silver-cyan water barrier dome."},
    {"batch": "B8", "card_id": "basic_coin_guard", "name": "星币守护", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE heavy embossed gold pentacle coin set solidly inside a carved stone shield-ring.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans, NO hands): ONE thick antique-gold engraved pentacle coin seated squarely inside a carved octagonal grey-stone shield plinth on dark #090a10 ground."},

    # 6 Status
    {"batch": "B8", "card_id": "status_mist", "name": "迷雾", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut scene: heavy pale-grey straight-hatched mist rolling over a dimly etched inverted stone star marker.",
     "prompt": "Pure dark woodcut atmosphere strictly matching the FIRST TWO references (NO humans, NO swirls): Heavy pale slate-grey fog banks carved with crisp straight horizontal ink lines rolling silently across a dark mossy stone marker etched with an upside-down star."},
    {"batch": "B8", "card_id": "status_scorch", "name": "灼痕", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: scorched charred parchment tarot sheet branded with glowing rust-crimson wax cracks on dark stone.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): A blackened charred parchment card resting on dark stone branded down its center by glowing dark-crimson ember cracks and melted rust-red wax seal."},
    {"batch": "B8", "card_id": "status_rust", "name": "锈蚀", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: corroded verdigris-and-rust antique brass astrolabe gears cracked on dark slab.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): Broken interlocking antique brass astrolabe gears heavily corroded with dull verdigris green and dark iron rust resting motionless on dark stone."},
    {"batch": "B8", "card_id": "status_crack", "name": "裂隙", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: dark carved stone slate fractured diagonally by a deep pitch-black fissure emitting faint pale inverted glyph lines.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): A heavy carved dark slate stone slab split diagonally across its middle by a jagged deep chasm crack faintly echoing an inverted bronze rune."},
    {"batch": "B8", "card_id": "status_chills", "name": "寒意", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: dark obsidian goblet rimmed with sharp crystalline ice-blue frost ferns on dark stone.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): A dark black-obsidian ceremonial chalice encased in sharp geometric silver-blue frost crystals standing on frozen slate."},
    {"batch": "B8", "card_id": "status_splinter", "name": "倒刺", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: jagged broken dark-steel blade shards entangled tightly in dry thorny brambles on dark earth.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): Two jagged snapped dark-steel sword fragments entangled tightly inside gnarled black thorny bramble vines on dark cracked earth."},

    # 6 Curse
    {"batch": "B8", "card_id": "curse_confusion", "name": "迷惘", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: cracked antique brass pocket compass with snapped crooked needles resting atop inverted star cloth.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): An antique shattered-glass brass compass with twisted split needles pointing opposite ways on dark slate inscribed with inverted geometric lines."},
    {"batch": "B8", "card_id": "curse_obsession", "name": "执念", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: weathered dark iron gauntlet sculpture gripping one tarnished copper coin wrapped tightly in crimson thread.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO living humans, NO faces): A heavy weathered dark-iron armor gauntlet sculpture resting on stone, fingers clenched tightly around ONE tarnished copper coin wound densely in taut crimson cords."},
    {"batch": "B8", "card_id": "curse_oblivion", "name": "遗忘", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: blank weathered parchment page crumbling quietly along edges into dark ash flakes over obsidian table.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): A weathered blank parchment tarot leaf resting on dark stone whose outer edges crumble steadily into quiet grey woodcut ash flakes."},
    {"batch": "B8", "card_id": "curse_fetter", "name": "宿缚", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: heavy dark-iron shackle chain padlocked tightly around a carved bronze star ring anchored to stone.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): Thick forged dark-iron chain links bolted and padlocked heavily around one engraved antique-gold astrolabe ring anchored to obsidian stone."},
    {"batch": "B8", "card_id": "curse_decay", "name": "枯萎", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: wilted drooping dry black rose resting across a cracked weathered brass pentacle coin relief.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): A dried withered drooping black rose shedding brittle petals across a fractured dull brass pentacle medallion on dark stone."},
    {"batch": "B8", "card_id": "curse_omen", "name": "厄兆", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: split bronze crow medallion resting beside a cracked dark hand-mirror reflecting a pale blood-moon.",
     "prompt": "Pure dark woodcut relic strictly matching the FIRST TWO references (NO humans): A bronze raven medallion cracked cleanly in two lying beside a shattered oval obsidian mirror reflecting a dim muted crimson crescent moon."},

    # 5 Token
    {"batch": "B8", "card_id": "coin_token", "name": "星币", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE crisp small gleaming antique-gold pentacle throwing coin poised on dark stone block.",
     "prompt": "Pure dark woodcut emblem strictly matching the FIRST TWO references (NO humans): ONE compact gleaming antique-gold five-pointed star pentacle coin resting squarely upright against a small carved obsidian block with faint golden dust."},
    {"batch": "B8", "card_id": "sword_token", "name": "风刃", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE slender steel wind-etched throwing dagger planted upright in dark cracked slate.",
     "prompt": "Pure dark woodcut emblem strictly matching the FIRST TWO references (NO humans): ONE sleek slender silver-cyan steel throwing stiletto etched with fine wind grooves planted at slight slant in dark slate rock."},
    {"batch": "B8", "card_id": "cup_token", "name": "月露", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE luminous silver-cyan dewdrop suspended softly inside a small carved dark-stone crescent bowl.",
     "prompt": "Pure dark woodcut emblem strictly matching the FIRST TWO references (NO humans): ONE pure luminous silver-teal water droplet glowing gently inside a tiny crescent-carved dark obsidian stone vessel."},
    {"batch": "B8", "card_id": "wand_token", "name": "星火", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE bright star-shaped amber ember spark glowing cleanly atop a small wrought-iron brazier cup.",
     "prompt": "Pure dark woodcut emblem strictly matching the FIRST TWO references (NO humans): ONE vibrant golden-amber four-point ember spark burning clearly atop a compact forged black-iron incense brazier on dark stone."},
    {"batch": "B8", "card_id": "blank_token", "name": "空白牌", "category": "misc_woodcut",
     "style_refs": [SW3_REF, SW6_REF], "extra_ref": None, "allow_human": False,
     "scene_check": "Pure woodcut artifact: ONE gold-rimmed uncarved blank parchment card lying on dark velvet stamped only with a faint golden '0' star seal.",
     "prompt": "Pure dark woodcut emblem strictly matching the FIRST TWO references (NO humans): ONE pristine ivory parchment card edged in thin antique-gold linework resting flat on dark indigo velvet, embossed lightly in its center with one tiny celestial zero-ring star."},
]

# =====================================================================
# B8 Part 2: 10 Non-Table Major Arcana (Anime Legend B-Tier, Luminous 4:3)
# =====================================================================
MAJOR_ARCANA_JOBS: list[dict] = [
    {
        "batch": "B8", "card_id": "major_00_fool", "name": "0·愚者", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "00_Fool.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy conversion of The Fool: carefree wanderer in bright feathered cap & embroidered tunic stepping buoyantly at sunny cliff edge holding white rose & staff bundle with joyful white dog beside; NO 0 / THE FOOL text.",
        "prompt": (
            "Reimagine the attached 1909 Fool card 100% into vibrant luminous modern anime fantasy card art (STRICTLY NO sepia wash, NO 0 numeral, NO title text): "
            "At the edge of a sunlit mountain cliff above radiant golden dawn clouds, a carefree bright-eyed young wanderer in richly embroidered tunic and feathered cap steps lightly forward holding a white mystic rose and slender wooden staff with bundle over shoulder, accompanied joyfully by a leaping little white dog. "
            "Add whisper-thin antique-gold Art Nouveau corner filigree strictly inside outer 4% corners. Leave 12% clean sky headroom above feathered cap!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_02_priestess", "name": "II·女祭司", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "02_High_Priestess.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy High Priestess: serene silver-blue robed priestess enthroned between black and white pillars wearing horned lunar-globe crown before pomegranate tapestry & crescent moon; NO II / text.",
        "prompt": (
            "Reimagine the attached 1909 High Priestess card 100% into serene luminous modern anime fantasy card art (STRICTLY NO sepia paper print, NO II numeral, NO text): "
            "Enthroned quietly between one obsidian pillar and one ivory temple column before a rich twilight tapestry woven with celestial pomegranates and palms, a tranquil silver-veiled High Priestess wears a delicate lunar-horns and full-moon crown, holding a glowing Torah scroll gently in her lap with a silver crescent moon shining at her feet. "
            "Add whisper-thin antique-gold corner filigree strictly inside 4% outer corners. Keep 12% headroom above lunar crown!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_03_empress", "name": "III·皇后", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "03_Empress.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy The Empress: warm gracious Empress crowned with twelve glowing stars in floral ivory gown reclining calmly amidst golden wheat field & lush forest stream beside heart shield; NO III / text.",
        "prompt": (
            "Reimagine the attached 1909 Empress card 100% into lush vibrant luminous anime fantasy card art (STRICTLY NO sepia wash, NO III numeral, NO text): "
            "Surrounded by shimmering golden twilight wheat stalks, quiet cypress groves, and a crystal woodland stream, a warm luminous Empress wearing a circlet of twelve gleaming stars and flowing pomegranate-embroidered ivory silk robes reclines calmly holding an antique golden scepter beside a carved heart-emblem cushion. "
            "Add whisper-thin antique-gold corner filigree strictly in outer 4% corners. Keep 12% headroom above starry crown!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_05_hierophant", "name": "V·教皇", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "05_Hierophant.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy Hierophant: dignified sage in crimson-gold vestments and tiered crown seated between temple pillars raising blessing gesture beside triple cross staff & crossed keys; NO V / text.",
        "prompt": (
            "Reimagine the attached 1909 Hierophant card 100% into dignified luminous anime fantasy card art (STRICTLY NO sepia wash, NO V numeral, NO text): "
            "Seated solemnly between twin carved stone sanctuary pillars in crimson-and-gold brocade vestments and radiant triple-tiered golden crown, a wise Hierophant raises his right hand in calm blessing while holding a tall triple-cross golden staff in his left, with gleaming crossed gold-and-silver keys resting at the stone dais. "
            "Add whisper-thin antique-gold corner filigree strictly in outer 4% corners. Leave 12% headroom above crown!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_09_hermit", "name": "IX·隐士", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "09_Hermit.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy The Hermit: solitary hooded sage atop snowy midnight mountain crest holding aloft a glowing six-point star lantern & tall wooden staff; NO IX / text.",
        "prompt": (
            "Reimagine the attached 1909 Hermit card 100% into atmospheric luminous anime fantasy card art (STRICTLY NO sepia wash, NO IX numeral, NO text): "
            "Standing solitary atop a snow-dusted midnight alpine ridge overlooking vast starry chasm clouds, a calm hooded sage wrapped in heavy slate-grey cloak leans lightly on a tall wooden pilgrim staff in one hand while raising a radiant lantern cradling a blazing six-pointed golden star high in the other. "
            "Add whisper-thin antique-gold corner filigree strictly in outer 4% corners. Leave 12% starry headroom above hood and lantern!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_12_hanged", "name": "XII·倒吊人", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "12_Hanged_Man.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy Hanged Man: tranquil enlightened figure suspended peacefully inverted by one ankle from living leafy wooden T-frame with bright golden halo glowing softly around head; NO XII / gore / text.",
        "prompt": (
            "Reimagine the attached 1909 Hanged Man card 100% into serene luminous anime fantasy card art (STRICTLY NO sepia wash, NO XII numeral, NO text, NO pain or gore): "
            "Suspended calmly and serenely upside-down by one ankle bound softly to a living budding T-shaped wooden beam against a deep starry twilight sky, a peaceful azure-and-crimson robed mystic folds hands serenely behind back while a warm radiant golden enlightenment halo shines clearly around their tranquil head. "
            "Add whisper-thin antique-gold corner filigree strictly in outer 4% corners. Frame wide enough so crossbar and halo stay 100% inside margins!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_14_temperance", "name": "XIV·节制", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "14_Temperance.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy Temperance: graceful radiant angel with crimson-gold wings standing by twilight iris pond smoothly pouring glowing starlight stream between two golden chalices; NO XIV / text.",
        "prompt": (
            "Reimagine the attached 1909 Temperance card 100% into luminous modern anime fantasy card art (STRICTLY NO sepia wash, NO XIV numeral, NO text): "
            "Standing serenely with one foot lightly touching crystal pond water and the other on mossy iris-lined stone before a distant mountain sun-crown path, a graceful luminous winged angel in flowing white robes marked with subtle gold solar triangle pours a shimmering radiant ribbon of starlight water smoothly diagonally between two golden chalices. "
            "Add whisper-thin antique-gold corner filigree strictly in outer 4% corners. Keep 12% headroom above head and wingtips!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_19_sun", "name": "XIX·太阳", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "19_Sun.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy The Sun: brilliant golden sun smiling warmly over bright garden stone wall bursting with glowing sunflowers & joyful banner-waving youth riding pale pony; NO XIX / text.",
        "prompt": (
            "Reimagine the attached 1909 Sun card 100% into joyful vibrant luminous anime fantasy card art (STRICTLY NO sepia wash, NO XIX numeral, NO text): "
            "Beneath a magnificent blazing golden sun radiating crisp warm beams across a bright azure sky above a sunlit garden wall overflowing with golden sunflowers, a jubilant flower-crowned youth in bright tunic rides a gentle snow-white pony joyfully waving a flowing crimson-amber silk banner. "
            "Add whisper-thin antique-gold corner filigree strictly in outer 4% corners. Keep 10%+ headroom above sun and banner!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_20_judgment", "name": "XX·审判", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "20_Judgement.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy Judgement: majestic radiant angel in dawn clouds blowing golden trumpet banner as luminous awakened souls rise gracefully over calm twilight sea below; NO XX / text.",
        "prompt": (
            "Reimagine the attached 1909 Judgement card 100% into awe-inspiring luminous anime fantasy card art (STRICTLY NO sepia wash, NO XX numeral, NO text): "
            "Parting dramatic golden dawn clouds across a deep sapphire sky, a majestic luminous celestial angel unfurls radiant scarlet-gold wings while sounding a gleaming golden trumpet draped with a white cross-banner, calling peaceful luminous souls rising in wonder from calm twilight ocean waves below. "
            "Add whisper-thin antique-gold corner filigree strictly in outer 4% corners. Keep 10%+ headroom above angel wings!"
        ),
    },
    {
        "batch": "B8", "card_id": "major_21_world", "name": "XXI·世界", "category": "anime_legend",
        "style_refs": [], "extra_ref": RWS_RAW / "21_World.png", "allow_human": True,
        "scene_check": "Luminous anime fantasy The World: graceful dancer draped in flowing violet-gold silk ribbons framed inside glowing oval laurel wreath with four starry cosmic corner emblems; NO XXI / text.",
        "prompt": (
            "Reimagine the attached 1909 World card 100% into triumphant luminous anime fantasy card art (STRICTLY NO sepia wash, NO XXI numeral, NO text): "
            "Suspended gracefully inside an illuminated oval laurel wreath woven with crimson-and-gold ribbons against deep cosmic midnight stars, an ethereal celestial dancer draped in flowing lavender-violet silk scarves holds twin slender luminous crystal wands, accompanied by delicate golden celestial guardian emblems in the four cosmic quadrants. "
            "Add whisper-thin antique-gold corner filigree strictly in outer 4% corners. Leave 10%+ starry headroom above wreath top!"
        ),
    },
]


def build_all_jobs() -> dict[str, list[dict]]:
    pub = json.loads((ROOT / "data/cards_public.json").read_text(encoding="utf-8"))
    misc = json.loads((ROOT / "data/cards_misc.json").read_text(encoding="utf-8"))
    chars: dict[str, dict] = {}
    for cp in sorted((ROOT / "data/characters").glob("*.json")):
        chars[cp.stem] = json.loads(cp.read_text(encoding="utf-8"))

    # Collect 89 B5-B7 character common cards (in deterministic character/card order)
    char_common_89: list[dict] = []
    v4_c01_jobs: list[dict] = []
    v4_c01_set = set(V4_C01_IDS)
    char_card_lookup: dict[str, dict] = {}

    for ch_id in sorted(chars.keys()):
        for c in chars[ch_id]["cards"]:
            cid = c["id"]
            char_card_lookup[cid] = c
            if cid in V5_BATCH1_20_IDS or c.get("rarity") == "rare":
                continue
            prompt_txt = CHAR_COMMON_PROMPTS.get(cid)
            if not prompt_txt:
                raise KeyError(f"Missing CHAR_COMMON_PROMPTS entry for {cid}")
            job = {
                "batch": "TBD",
                "card_id": cid,
                "name": c["name"],
                "category": "char_common_woodcut",
                "style_refs": [SW3_REF, SW6_REF],
                "extra_ref": None,
                "allow_human": False,
                "scene_check": f"Pure woodcut relic/artifact still-life ONLY (STRICTLY ZERO humans/faces/hands): {prompt_txt}",
                "prompt": (
                    "Pure dark woodcut artifact/relic still-life strictly in the bold heavy-ink style of the TWO attached Sword references "
                    "(STRICTLY ZERO humans, ZERO faces, ZERO hands, ZERO eyes, ZERO humanoid silhouettes!): "
                    + prompt_txt
                    + " Centered cleanly with 10%+ quiet dark margins on all sides."
                ),
            }
            if cid in v4_c01_set:
                job["batch"] = "B8"
                v4_c01_jobs.append(job)
            else:
                char_common_89.append(job)

    assert len(char_common_89) == 89, f"Expected 89 char commons, got {len(char_common_89)}"
    assert len(v4_c01_jobs) == 4, f"Expected 4 v4_c01 jobs, got {len(v4_c01_jobs)}"
    # Preserve exact user-requested order for the 4 v4_c01 regens: grok_c01, deepseek_c01, chatgpt_c01, kimi_c01
    v4_order = {cid: i for i, cid in enumerate(V4_C01_IDS)}
    v4_c01_jobs.sort(key=lambda j: v4_order[j["card_id"]])

    b5 = []
    for j in char_common_89[:30]:
        j["batch"] = "B5"
        b5.append(j)
    b6 = []
    for j in char_common_89[30:60]:
        j["batch"] = "B6"
        b6.append(j)
    b7 = []
    for j in char_common_89[60:]:
        j["batch"] = "B7"
        b7.append(j)

    # Wrap MISC_JOBS prompts with explicit woodcut still-life header
    b8_misc: list[dict] = []
    misc_ids_data = {m["id"] for m in misc if not m["id"].startswith("legend_")}
    assert len(MISC_JOBS) == 21 and {j["card_id"] for j in MISC_JOBS} == misc_ids_data
    for j in MISC_JOBS:
        jc = dict(j)
        jc["prompt"] = (
            "Pure dark woodcut relic/emblem still-life strictly in the bold heavy-ink style of the TWO attached Sword references "
            "(ZERO living humans, ZERO faces, ZERO swirls): "
            + jc["prompt"]
            + " Centered cleanly inside 10% margins."
        )
        b8_misc.append(jc)

    b8 = b8_misc + list(MAJOR_ARCANA_JOBS) + v4_c01_jobs

    batches = {
        "B2": list(B2_JOBS),
        "B3": list(B3_JOBS),
        "B4": list(B4_JOBS),
        "B5": b5,
        "B6": b6,
        "B7": b7,
        "B8": b8,
    }

    # Global sanity checks
    all_jobs = [j for blist in batches.values() for j in blist]
    all_ids = [j["card_id"] for j in all_jobs]
    assert len(all_ids) == 183, f"Expected 183 total jobs, got {len(all_ids)}"
    assert len(set(all_ids)) == 183, "Duplicate card_id detected!"
    assert not (set(all_ids) & V5_BATCH1_20_IDS), f"Overlap with Batch 1: {set(all_ids) & V5_BATCH1_20_IDS}"

    # Verify public/char/misc coverage matches 193 playable + 10 major
    pub_ids = {c["id"] for c in pub}
    expected_playable = pub_ids | {m["id"] for m in misc} | set(char_card_lookup.keys())
    assert len(expected_playable) == 193
    major_ids = {j["card_id"] for j in MAJOR_ARCANA_JOBS}
    assert (set(all_ids) - major_ids) | V5_BATCH1_20_IDS == expected_playable, "Playable coverage mismatch!"

    # Verify all refs exist on disk
    for j in all_jobs:
        for rp in j["style_refs"]:
            if not rp.is_file():
                raise FileNotFoundError(f"{j['card_id']} missing style_ref: {rp}")
        if j.get("extra_ref") is not None and not j["extra_ref"].is_file():
            raise FileNotFoundError(f"{j['card_id']} missing extra_ref: {j['extra_ref']}")

    return batches


if __name__ == "__main__":
    batches = build_all_jobs()
    total = 0
    for k, v in batches.items():
        total += len(v)
        print(f"{k}: {len(v)} cards (first={v[0]['card_id']}, last={v[-1]['card_id']})")
    print(f"TOTAL={total} cards verified OK.")
