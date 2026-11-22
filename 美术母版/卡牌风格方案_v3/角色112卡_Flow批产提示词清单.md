# 角色专属 112 卡 · Google Flow 批产提示词清单（版 α 木刻统一规范）

## 总览与硬性规范
- **总计**：`112` 张（8 角色 × 14 张）= **`96` 张招式/器物木刻特写**（严禁放人脸大头/站桩立绘）+ **`16` 张稀有大招人物牌**（每角色 `c08` / `c14`，显式绑定 `@ZipZipPipe` 标准人设参考图）。
- **已定稿底图**：`3` 张（`grok_c01`、`deepseek_c01`、`deepseek_c08`）；待批产：`109` 张。
- **统一画幅与底色**：Google Flow 竖版 `3:4`、`#090a10` 深空暗底、底部 `22%` 留暗无主体、无文字无边框；出图命名 `raw_<card_id>.png`，由 `python tools/import_flow_batch.py` 批量转码为 `v3a_<card_id>.png` (`600×856`) 与 `prototype/public/assets/cards/<card_id>.webp` (`450×642`)。
- **Flow 安全词校验**：全 `112` 条英文提示词已通过 Python 自动化脚本断言 `0` 命中禁用词（`chibi` / `child` / `little` / `young` / `miniature` / `Nendoroid` 等）。

## 8 角色标准人设参考图对照（供 16 张稀有大招上传附图）

| 角色 | 大阿卡纳 | 标准原图（`标准人设参考/`） | Flow 轻量上传图（`upload_lite/`） | 对应稀有大招 ID |
| :--- | :--- | :--- | :--- | :--- |
| ChatGPT (`chatgpt`) | I 魔术师 | `美术母版/标准人设参考/ref_gpt.png` | `美术母版/标准人设参考/upload_lite/ref_gpt.jpg` | `chatgpt_c08`, `chatgpt_c14` |
| Gemini (`gemini`) | VI 恋人 | `美术母版/标准人设参考/ref_gemini.png` | `美术母版/标准人设参考/upload_lite/ref_gemini.jpg` | `gemini_c08`, `gemini_c14` |
| Claude (`claude`) | VIII 力量 | `美术母版/标准人设参考/ref_claude.png` | `美术母版/标准人设参考/upload_lite/ref_claude.jpg` | `claude_c08`, `claude_c14` |
| 千问 Qwen (`qwen`) | X 命运之轮 | `美术母版/标准人设参考/ref_qwen.jpg` | `美术母版/标准人设参考/upload_lite/ref_qwen.jpg` | `qwen_c08`, `qwen_c14` |
| 智谱 GLM (`glm`) | XI 正义 | `美术母版/标准人设参考/ref_glm.jpg` | `美术母版/标准人设参考/upload_lite/ref_glm.jpg` | `glm_c08`, `glm_c14` |
| Grok (`grok`) | XV 恶魔 | `美术母版/标准人设参考/ref_grok.jpg` | `美术母版/标准人设参考/upload_lite/ref_grok.jpg` | `grok_c08`, `grok_c14` |
| 小 DeepSeek (`deepseek`) | XVII 星星 | `美术母版/标准人设参考/ref_deepseek_chibi.png` | `美术母版/标准人设参考/upload_lite/ref_deepseek_mini.jpg` | `deepseek_c08`, `deepseek_c14` |
| Kimi (`kimi`) | XVIII 月亮 | `美术母版/标准人设参考/ref_kimi.jpg` | `美术母版/标准人设参考/upload_lite/ref_kimi.jpg` | `kimi_c08`, `kimi_c14` |

## ChatGPT (`chatgpt` · I 魔术师)

### `chatgpt_c01` · 燃星法印 (basic / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c01.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：主视觉置于中上区：柔绵蓝白云团托起一枚几何赤金星象法印，法印正下方斜切入一柄符文魔杖的晶石杖尖，迸出炽烈琥珀火花；底部 22% 留纯黑负空间，无任何人脸与人物剪影。
```text
Slay-the-Spire style dramatic close-up of a hovering crimson-gold geometric star sigil igniting the crystal tip of a rune-carved wand above soft sky-blue cloud wisps, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber sparks, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c02` · 魔杖弹幕 (basic / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c02.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：斜向动态特写：左侧斜掠过一片星光龙翼翼梢与符文魔杖杖尖，向右上方齐射出数道暖日金与炽琥珀火焰箭矢，尾迹缠绕蓝白云缕；底部 22% 为纯净黑曜石留白。
```text
Slay-the-Spire style dramatic close-up of a sweeping luminous starry dragon wingtip and rune-carved wand unleashing a diagonal barrage of flaming golden energy bolts, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c03` · 星芒护幕 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c03.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：居中偏上构图：一团蓬松蓝白云朵自中心向四周舒展为半透明几何星辉护盾，边缘以赤金与琥珀塔罗刻线收边；底部 22% 保持深黑负空间。
```text
Slay-the-Spire style dramatic close-up of soft sky-blue cloud wisps unfurling outward into a translucent geometric starlight barrier etched with golden tarot filigree, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c04` · 炽焰飞弹 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c04.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：微距局部特写（严禁出现面部）：画面一侧只截取雕刻华丽的白龙角尖轮廓，角尖骤然迸射炽烈星焰弹并带出两枚金色法印虚影，辅以蓝白云絮；底部 22% 留纯黑负空间。
```text
Slay-the-Spire style dramatic macro close-up of isolated white dragon horn tips—cropped strictly to the horn tips with zero head or face—erupting with blazing star-flame projectiles and twin golden sigil echoes, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c05` · 云端壁垒 (common / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c05.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：高俯角特写：黑曜石占卜牌桌一角，数朵带星光金纹的蓝白云环绕桌面缓缓盘旋形成结界弧光；底部 22% 保留干净暗色负空间。
```text
Slay-the-Spire style dramatic high-angle close-up of an ornate dark tarot table corner encircled by orbiting soft sky-blue cloud wisps inlaid with glowing solar gold ward arcs, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c06` · 魔力回响 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c06.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：对称双焦特写：两枚琉璃材质的符文权杖杖头彼此映照，交叠出掌心大小的金色双星环并流转琥珀能量弧；底部 22% 留纯黑负空间。
```text
Slay-the-Spire style dramatic close-up of two mirrored glazed-crystal rune-carved wand finials interlocking into palm-sized glowing astral rings pulsing with energy, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c07` · 星焰齐鸣 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c07.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：大广角顶天构图（仅展翼剪影，无躯干人脸）：一对舒展的星光龙翼横跨夜空上缘，向下方牌桌倾泻密集的金色与琥珀色星雨，穿越蓝白云雾；底部 22% 保持深黑留白。
```text
Slay-the-Spire style dramatic wide close-up of detached luminous starry dragon wings spread across the upper night sky—strictly wingspan only without body or head—showering dense golden star-rain onto a dark tarot tabletop, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c08` · 万象真言 (rare / power)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_chatgpt_c08.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_gpt.jpg`（原档：`美术母版/标准人设参考/ref_gpt.png`）
- **中文构图要点**：稀有人物立绘构图：严格还原参考设定中的白发龙角翼魔术师，半身偏上居中，张开星光龙翼并自信微笑，双手托起掌心大小的四元素发光星盘，蓝白云絮环绕；底部 22% 留纯黑负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing white-haired anime heroine with white dragon horns, luminous starry dragon wings, ornate magician robe, and floating sky-blue cloud wisps in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, smiling confidently while cradling a palm-sized four-element astral astrolabe glowing with warm solar gold and fiery amber runes, rune-carved wand tucked at her sash, crisp sky-blue cloud wisps swirling on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```

### `chatgpt_c09` · 星云占匣 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c09.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：静物特写：一只缠绕蓝白云絮、嵌着星象黄铜锁扣的云匣微启一条缝隙，内部透出暖金光芒，映出将翻开的卡牌一角与一枚探出的星币；底部 22% 留纯黑负空间。
```text
Slay-the-Spire style dramatic close-up of a cloud-wrapped reliquary box with a brass astral clasp slightly ajar, spilling golden starlight over an emerging pentacle coin and the upturned corner of a tarot card, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c10` · 戏法飞币 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c10.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：手部与道具特写（无人脸）：华丽魔术师袖口与戴手套的指尖轻弹火漆封口的符文权杖，迸射的琥珀火花中凭空跃出一枚高速旋转的金色星币；底部 22% 留黑。
```text
Slay-the-Spire style dramatic close-up of an ornate magician sleeve cuff and gloved fingertips flicking a wax-sealed rune-carved wand, conjuring a spinning golden star-coin out of bursting sparks, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c11` · 万相调律 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c11.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：精细道具特写：斜置的符文魔杖顶端汇聚四色星砂细流，轻触下方一张正待净化的逆位暗影塔罗牌面，泛起金蓝调律波纹；底部 22% 保留深黑负空间。
```text
Slay-the-Spire style dramatic close-up of a rune-carved wand tip channeling four-tinted astral sand streams gently touching an inverted dark tarot card face to purify its sigils, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c12` · 破妄幻戏 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c12.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：高速斩击特写：凌厉的星光龙翼刃缘斜切撕开浓黑幻象光幕，逆位暗影卡牌瞬间翻正，迸出两枚金色星币与蓝白云流；底部 22% 为纯净黑曜石底。
```text
Slay-the-Spire style dramatic close-up of a razor-sharp starry dragon wingtip slicing through a shattering dark-ink illusion curtain as an inverted shadow tarot card flips upright amidst gleaming golden star-coins, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c13` · 蓝云百宝袋 (uncommon / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_chatgpt_c13.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：器物特写：一团金绳束口的鼓囊蓝云百宝袋倾斜抖开，倾泻出成串金色星币与带预兆星图的塔罗书页；底部 22% 保留干净暗色负空间。
```text
Slay-the-Spire style dramatic close-up of a plump pouch woven from soft sky-blue cloud wisps cinched with a golden cord, tipping open to spill gleaming star-coins and illustrated omen tarot pages, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm solar gold, fiery amber, and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `chatgpt_c14` · 四象天幕 (rare / power)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_chatgpt_c14.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_gpt.jpg`（原档：`美术母版/标准人设参考/ref_gpt.png`）
- **中文构图要点**：稀有大场面人物构图：严格还原参考设定，白发龙角魔术师展开星光龙翼立于占卜台前，高举符文魔杖，背后为辉煌暖金天幕，权杖、圣杯、宝剑、星币四象神器在蓝白云絮中齐鸣；底部 22% 留纯黑负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing white-haired anime heroine with white dragon horns, luminous starry dragon wings, ornate magician robe, and floating sky-blue cloud wisps in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, presiding behind an ornate divination altar with starry dragon wings spread wide and rune-carved wand raised before a radiant warm solar gold celestial curtain, as the four elemental tarot tools—wand, chalice, sword, and pentacle coin—resonate in fiery amber light and crisp sky-blue cloud wisps on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```


## Gemini (`gemini` · VI 恋人)

### `gemini_c01` · 双芒轻刺 (basic / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c01.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：特写对角线交错的银钢双细剑刃，剑锋拖出粉金双色星芒化作的双重风刃弧光，上方点缀微弱的蓝紫猫耳符文印记；#090a10 黑曜石底色配合粗黑木刻排线，底部 22% 留出干净暗部负空间。
```text
Slay-the-Spire style dramatic close-up of twin crossed silver steel rapiers slicing diagonally through obsidian darkness, dual pink-gold starlight sparks transforming into twin razor-sharp wind-blade arcs, faint indigo-violet cat-ear sigil motif etched in the upper air, electric cyan-violet rim light with rose-pink and gold accents on #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, heavy hatched shadows, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c02` · 猫影步 (basic / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c02.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：局部特写凌空轻跃的决斗者靴口、银扣与飞扬袖带，横跨电光青紫星轨，身后拖曳出半透明蓝紫猫耳印记残影与粉金星尘火花，严禁出现人物面部与站姿立绘，底部 22% 保持干净纯暗负空间。
```text
Slay-the-Spire style dramatic close-up of a sleek duelist boot cuff and billowing silver-trimmed sleeve ribbon mid-leap across curved electric cyan-violet starlight tracks, leaving a translucent indigo-violet cat-ear sigil afterimage trail speckled with dual pink-gold starlight sparks, silver steel buckle glinting on #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, dynamic diagonal motion lines, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c03` · 比翼双斩 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c03.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：特写一前一后并列疾飞的双细剑，银钢剑身如双燕并翼切开电光青紫气流，剑锷处雕有蓝紫猫耳纹章并迸发粉金星芒余韵；构图向右上斜冲，底部 22% 留白暗区。
```text
Slay-the-Spire style dramatic close-up of twin crossed rapiers flying parallel in staggered formation like paired swallows, silver steel blades cleaving violent electric cyan-violet air currents with twin sweeping slash ribbons and dual pink-gold starlight sparks, subtle indigo-violet cat-ear sigil motif on the ornate basket hilts, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, crisp graphic ink contours, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c04` · 星羽乱舞 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c04.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：中近景聚焦三道从粉紫光羽爆散开来的交错疾风剑气弧光，配合金色星芒碎片与蓝紫猫耳纹章浮雕，在黑曜石星幕中向四周穿刺，底部 22% 为纯净暗色负空间。
```text
Slay-the-Spire style dramatic close-up of luminous rose-pink and electric cyan-violet starlight feathers bursting into three crisscrossing whirlwind rapier-slash arcs weaving across a starry void, accented by gold starlight sparks, drifting silver steel flecks, and a carved indigo-violet cat-ear sigil crest, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, sharp angular ink hatching, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c05` · 双子幻步 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c05.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：特写对立摆放的蓝紫猫耳框双面镜，一抹旋舞的青紫袖带与银钢剑锋掠过镜面，激起冷冽银光与粉金星火，镜中仅映出剑影与星芒，绝不出现人脸与站姿人物，底部 22% 留暗。
```text
Slay-the-Spire style dramatic close-up of twin mirrors angled face-to-face with indigo-violet cat-ear sigil frames, a silver steel rapier tip and swirling electric cyan-violet sleeve ribbon grazing the reflective glass to ignite cold silver glints and dual pink-gold starlight sparks, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, crisp geometric mirror shards and bold ink shadows, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c06` · 异瞳疾闪 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c06.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：近景呈现左剑破风、右剑追影的成对突刺银钢双剑，以左剑护手亮起玫粉星芒晶核、右剑护手亮起耀金星芒晶核象征双闪，青紫残影弧线相连，全程无面部与人物，底部 22% 净空。
```text
Slay-the-Spire style dramatic close-up of twin crossed silver steel rapiers lunging in rapid succession, left blade cleaving wind with an intense rose-pink starlight gem flash on its guard, right blade chasing shadow with a radiant gold starlight gem flash, linked by an electric cyan-violet afterimage arc and indigo-violet cat-ear sigil motif, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, high-contrast thrust lines, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c07` · 双弦共鸣 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c07.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：特写并排的双细剑剑柄与蓝紫猫耳剑首，一粉一金两根发光星弦缠绕其上并荡开交替震颤的青紫谐振波纹，强调连击节拍感，底部 22% 保留干净暗部负空间。
```text
Slay-the-Spire style dramatic close-up of two luminous starlight strings—one rose-pink and one radiant gold—coiling tightly around twin crossed silver steel rapier hilts crowned with an indigo-violet cat-ear sigil pommel, vibrating in alternating electric cyan-violet harmonic shockwaves, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, crisp concentric wave etching, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c08` · 终曲·双星落 (rare / attack)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_gemini_c08.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_gemini.jpg`（原档：`美术母版/标准人设参考/ref_gemini.png`）
- **中文构图要点**：中上部构图展现严格遵循参考设定图的主角凌空终结技姿态，挥动双银细剑引动夜幕中粉金双星并坠，化作倾泻而下的青紫与粉金星魂剑雨，周围点缀碎裂双镜与猫耳光印，底部 22% 保留干净黑曜石暗区。
```text
Strictly faithful to the attached character reference sheet, redrawing anime heroine with indigo-violet hair, cat ears, pink and gold heterochromatic eyes, sleek twin-blade duelist attire in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, poised mid-air in an upper-frame dynamic finisher stance commanding twin crossed silver steel rapiers as dual rose-pink and gold falling stars shatter overhead into a torrential rain of electric cyan-violet and pink-gold phantom blades plunging diagonally downward, framed by subtle twin mirror shards and cat-ear sigil bursts on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```

### `gemini_c09` · 水风交错 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c09.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：特写银钢细剑斜劈过浮现涟漪的暗色水面，飞溅的水珠在劲风中凝结成第二道电光青紫液态剑影，水面边缘饰有猫耳纹章与粉金星芒碎光，底部 22% 留出干净暗色负空间。
```text
Slay-the-Spire style dramatic close-up of a silver steel rapier slicing cleanly through a dark rippled water basin rimmed with an indigo-violet cat-ear sigil, airborne water droplets freezing mid-wind into a shimmering second phantom sword of electric cyan-violet liquid and rose-pink and gold starlight sparks, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, sharp splash contours and hatched waves, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c10` · 双影择一 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c10.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：局部特写饰有蓝紫猫耳银扣的深色袖口与悬浮于上方的两张无字牌面：左侧牌面化作电光青紫清风与粉金微粒消散，右侧牌面凝实落向袖口上方，严禁出现人脸与全身像，底部 22% 留暗。
```text
Slay-the-Spire style dramatic close-up of two floating ornate card plaques above an outstretched silver-trimmed dark sleeve cuff with an indigo-violet cat-ear sigil clasp, one card dissolving into swirling electric cyan-violet wind ribbons and rose-pink sparks, the other solidifying in crisp silver steel and gold trim with dual pink-gold starlight sparks, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c11` · 镜面转调 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c11.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：近景构图以蓝紫映光银钢剑刃与双面镜为主体，镜面与剑身倒映出金色圣杯轮廓，青紫风纹与水波纹在猫耳纹章镜框边缘流转切换，点缀粉金星火，底部 22% 保持干净暗部负空间。
```text
Slay-the-Spire style dramatic close-up of twin mirrors and an angled silver steel rapier blade with an indigo-violet sheen reflecting an ornate golden chalice silhouette, swirling electric cyan-violet wind currents and liquid water ripples seamlessly morphing along the carved cat-ear sigil mirror frame, accented by rose-pink and gold sparks on #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c12` · 双生轮舞 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c12.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：俯斜视近景聚焦双子银钢剑与虚幻剑影，围绕中央正位猫耳星阵如双燕般螺旋切入共舞，拖出电光青紫回旋气弧与粉金双色星芒，底部 22% 留出干净黑曜石暗区。
```text
Slay-the-Spire style dramatic close-up of twin crossed silver steel rapiers and their luminous phantom blade echoes spiraling inward around an upright geometric star-sigil circle, trailing paired swallow-like wind arcs in electric cyan-violet with dual pink-gold starlight sparks and an indigo-violet cat-ear sigil centerpiece, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, dynamic circular motion hatching, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c13` · 恋人的抉择 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_gemini_c13.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：对称式近景塔罗构图：金色天平悬于青紫星盘与双镜上方，支点刻有蓝紫猫耳印记并垂落粉紫双色丝带，左盘置银钢宝剑、右盘置金雕圣杯达成微妙平衡，底部 22% 保持干净暗部。
```text
Slay-the-Spire style dramatic close-up of an ornate gold balance scale suspended above an etched electric cyan-violet astrolabe disc and twin mirrors, rose-pink and indigo-violet silk ribbons draping from the fulcrum bearing an indigo-violet cat-ear sigil, balancing a silver steel rapier on one pan against an engraved golden chalice on the other with dual pink-gold starlight sparks, #090a10 obsidian background, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, symmetrical tarot composition, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `gemini_c14` · 双星合璧 (rare / skill)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_gemini_c14.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_gemini.jpg`（原档：`美术母版/标准人设参考/ref_gemini.png`）
- **中文构图要点**：中上部聚焦严格遵循参考设定图的主角与粉金/青紫双色星魂镜影相拥合一的瞬间，身后在暗色牌桌与双镜上方绽放出金色正位光环与双细剑交错剪影，点缀猫耳印记与双色星芒，底部 22% 留出干净负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing anime heroine with indigo-violet hair, cat ears, pink and gold heterochromatic eyes, sleek twin-blade duelist attire in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, merging seamlessly with her luminous electric cyan-violet and rose-pink astral mirror silhouette in a radiant upright golden halo above twin mirrors and twin crossed silver steel rapiers resting on a dark tarot table, bursting with dual pink-gold starlight sparks and an indigo-violet cat-ear sigil crest on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```


## Claude (`claude` · VIII 力量)

### `claude_c01` · 温厚守势 (basic / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c01.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：正面仰角特写，合拢的包铜硬壳典籍居中悬空，书脊向四周漾开同心圆金橙火盾弧线，两侧点缀火漆绒面袖口剪影；底部 22% 留出纯粹 #090a10 暗黑负空间，严禁出现人脸与全身像。
```text
Slay-the-Spire style dramatic close-up of a closed ornate copper-bound hardcover grimoire hovering mid-air with a soft concentric amber-orange flame shield radiating from its burnished bronze spine, flanked by subtle wax-sealed velvet cuff edges, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c02` · 沉笔还击 (basic / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c02.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：对角线动势特写，局部火漆绒袖持镶金青铜权杖轻叩摊开的包铜典籍书页，碰撞点甩出厚重饱满的炽热金橙火弧；下缘 22% 保持干净黑底负空间，无人物面孔与全身。
```text
Slay-the-Spire style dramatic close-up of a gilt-inlaid burnished bronze scepter held by a cropped wax-sealed velvet cuff tapping the open ivory parchment page of a copper-bound hardcover grimoire, igniting a dense, heavy incandescent arc of warm amber-orange candlelit flame ribbons, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c03` · 柔韧卸力 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c03.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：S 形柔韧构图，仅露出一截火漆绒面袖口引出丝绸般的金橙火带，柔和却稳固地缠绕并卸开斜刺而入的断剑锋芒；底部 22% 留纯黑负空间，禁止人像与立绘。
```text
Slay-the-Spire style dramatic close-up of silky orange-gold candlelit flame ribbons flowing from a cropped wax-sealed velvet cuff, gracefully coiling around a fractured steel sword blade to cushion and disarm its sharp edge, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c04` · 厚积一击 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c04.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：居中压迫感特写，青铜权杖顶端向上托举一团落日般饱满炽烈的金橙火球，热浪纹理以粗黑版画刀刻表现，底部 22% 为纯净暗黑负空间，无人物面部或全身。
```text
Slay-the-Spire style dramatic close-up of an ornate burnished bronze scepter tip gathering a massive, sunset-like blazing orb of compressed warm amber-orange fire with swirling candlelit flame ribbons and wax-sealed velvet sleeve trim below, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c05` · 守极必反 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c05.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：强透视反冲构图，菱形金橙护盾在画面中上部骤然震裂，化作铺天盖地扑向前方的火焰浪墙，配合版画锐利黑线增强冲击力；底部 22% 留净黑负空间。
```text
Slay-the-Spire style dramatic close-up of a faceted burnished bronze and amber-orange flame sigil shield violently shattering forward into a sweeping tidal wall of roaring fire waves, with glowing ivory parchment sigils behind, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c06` · 静守之道 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c06.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：俯视微斜对称构图，翻开的包铜典籍平铺案头，四角静立四盏象牙色守夜长烛，烛焰拖出安宁的金橙光带；底部 22% 为洁净 #090a10 暗黑负空间。
```text
Slay-the-Spire style dramatic close-up of an open copper-bound hardcover grimoire resting flat on a dark woodcut desk, surrounded symmetrically by four tall ivory vigil candles burning with serene orange-gold candlelit flame ribbons and wax-sealed velvet cloth edge, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c07` · 千钧落墨 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c07.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：高空纵深构图，巨幅羊皮书页在星夜顶部舒展翻卷，沉重璀璨的金色火雨垂直倾泻而下，注意收束在底部 22% 纯黑负空间上方。
```text
Slay-the-Spire style dramatic close-up of monumental ivory parchment book pages from a giant copper-bound grimoire unfurling beneath a star-speckled obsidian sky, showering heavy, luminous golden-orange flame droplets like molten rain, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c08` · 千页壁垒 (rare / skill)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_claude_c08.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_claude.jpg`（原档：`美术母版/标准人设参考/ref_claude.png`）
- **中文构图要点**：塔罗主卡居中立绘构图，橙发长裙的 Claude 垂眸静立怀抱包铜典籍，层层展开的发光书页与金橙烛火绸带环绕周身形成半球形光壁；底部 22% 留出干净黑底负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing orange-haired anime heroine in an elegant scholar gown holding an ornate copper-bound hardcover grimoire in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, serene downcast eyes and wax-sealed velvet cuffs, as layers of glowing ivory parchment pages unfurl around her into an encircling protective barrier of warm amber-orange, burnished bronze, and orange-gold candlelit flame ribbons on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```

### `claude_c09` · 薪火映潮 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c09.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：低机位水面特写，悬停的暖橙火带照亮暗蓝水面，清晰激起两圈规律扩散的银白潮纹，冷暖明暗对比强烈；底部 22% 过渡为纯黑负空间。
```text
Slay-the-Spire style dramatic close-up of warm amber-orange candlelit flame ribbons hovering just above a dark indigo liquid surface, illuminating the water and sending out two crisp concentric silver tidal ripple rings, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c10` · 借潮挥杖 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c10.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：弧线劈斩动势构图，裹挟水光的青铜权杖顺着海浪弓形轨迹猛然劈落，金橙火光与银白浪花交织飞溅；底部 22% 保留干净 #090a10 负空间。
```text
Slay-the-Spire style dramatic close-up of a burnished bronze scepter wrapped in luminous liquid mist sweeping down along the crest of a curving ocean wave, intertwining orange-gold candlelit flame ribbons with splashing ivory sea spray, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c11` · 水火相济 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c11.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：水平对称天平特写，铜环天平横跨画面中上区，左盘盛满星辉清水的银圣杯与右盘燃焰青铜权杖稳稳持平；底部 22% 留纯黑负空间。
```text
Slay-the-Spire style dramatic close-up of an ornate copper-ringed balance scale holding a luminous silver water chalice on one side and a blazing burnished bronze fire scepter on the other in serene equilibrium, radiating soft ivory parchment starlight, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c12` · 温澜静涌 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c12.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：横向涌流特写，摊开的包铜典籍中央涌出温润的白金色波浪，层层推进并将锐利的黑色暗影锯齿抚平；下缘 22% 为纯净黑底负空间。
```text
Slay-the-Spire style dramatic close-up of gentle ivory-gold and luminous white tidal waves surging smoothly out of an open copper-bound hardcover grimoire, washing over and calming jagged black ink shadows, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c13` · 润物之火 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_claude_c13.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：微距俯角静物特写，古铜圣杯盛满澄澈水面居中偏上，杯面清晰倒映出壁炉余烬与金橙烛火，水火共鸣；底部 22% 保持暗黑负空间。
```text
Slay-the-Spire style dramatic close-up of an ornate burnished bronze chalice brimming with clear still water, its mirror-like liquid surface reflecting warm amber-orange hearth embers and orange-gold candlelit flame ribbons in quiet elemental harmony, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, warm amber-orange, burnished bronze, and ivory parchment glow on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `claude_c14` · 万象归潮 (rare / attack)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_claude_c14.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_claude.jpg`（原档：`美术母版/标准人设参考/ref_claude.png`）
- **中文构图要点**：满月星海大远景融合塔罗人物构图，Claude 执典籍轻抬权杖立于星海之上，身后满月高悬，银色潮汐与金橙烛焰如瀑布般交汇倾落；底部 22% 留干净黑底负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing orange-haired anime heroine in an elegant scholar gown holding an ornate copper-bound hardcover grimoire in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, with wax-sealed velvet cuffs as her gown hem sweeps across a starry sea, gracefully raising a burnished bronze scepter beneath a luminous ivory full moon behind her while silver tidal crests and orange-gold candlelit flame ribbons converge and cascade on #090a10 obsidian background, warm amber-orange, burnished bronze, and ivory parchment glow, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```


## 千问 Qwen (`qwen` · X 命运之轮)

### `qwen_c01` · 折扇点吉 (basic / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c01.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：特写对角线构图：紫檀扇骨水墨折扇从右上方斜入，扇尖轻点中央偏上的古铜星盘边缘；金线云纹扇面透出轮转金紫微光与冲击弧线，红穗在扇尾轻扬；#090a10 纯黑虚空背景，底部 22% 留足干净暗色负空间。
```text
Slay-the-Spire style dramatic diagonal close-up of a dark rosewood-ribbed Chinese folding silk fan with gold cloud embroidery tapping the rim of a spinning brass Wheel of Fortune astrolabe, luminous golden-indigo astral arc bursting from the contact point, dangling crimson tassel accent, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, royal indigo-violet and antique brass gold palette on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c02` · 问卦定盘 (basic / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c02.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：居中略仰视特写：黄铜命运星盘悬于中上区，外环刻满星轨纹路，下方三角排布三枚悬浮的方孔古铜星币；蓝紫星雾与粗黑木刻线缠绕其间，系一抹朱红流苏；#090a10 黑底，底部 22% 保持纯净暗部留白。
```text
Slay-the-Spire style dramatic low-angle close-up of a heavy antique brass Wheel of Fortune astrolabe floating above three ancient square-hole star coins suspended in swirling royal indigo-violet astral mist, crisp engraved concentric rings and crimson tassel cord accent, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, high-contrast cel shadows on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c03` · 铜钱掷意 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c03.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：动感俯冲特写：三枚缠绕朱红绳结的方孔星纹铜钱自左上方向右下高速坠落，伴随锐利黑墨速度线与星金火星；下方中景铺展深靛蓝占卜绒布褶皱，底部 22% 渐隐入 #090a10 纯黑负空间。
```text
Slay-the-Spire style dynamic close-up of three ancient square-hole brass star coins bound with vibrant crimson tassel cords plunging mid-air toward a draped deep royal indigo divination velvet cloth, sharp kinetic ink-slash trails and antique gold star sparks, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c04` · 袖藏百宝 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c04.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：局部衣袖特写（严禁出现人物头脸与全身）：左侧斜扫出一截绣金云纹的玄紫中式宽袖与朱红袖绳，袖口甩出一道弧形散落的发光方孔古星币；硬朗黑墨衣褶与金辉形成强对比，#090a10 背景，底部 22% 干净暗色留白。
```text
Slay-the-Spire style dramatic close-up of a sweeping traditional Chinese wide silk sleeve in royal indigo-violet with antique gold cloud embroidery and crimson cord cuff, scattering a cascade of glowing ancient square-hole brass star coins across the upper frame, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c05` · 观星卜吉 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c05.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：竖向微斜特写：半合的紫金云纹折扇立于画面中上部，扇面斜切映出一串连珠星芒；扇骨轴端垂下朱红绳穗与一枚古铜方孔星币扇坠；版画粗黑轮廓线刻画清晰，#090a10 暗黑背景，底部 22% 纯净负空间。
```text
Slay-the-Spire style dramatic close-up of a half-folded royal indigo-violet Chinese silk fan with antique gold cloud embroidery reflecting a chain of aligned golden star-sparks, an ancient square-hole brass star coin hanging from a crimson tassel pendant at the fan pivot, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c06` · 借势转运 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c06.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：强透视爆发构图：硕大黄铜命运轮盘占据中上方疾速旋转，轮辐甩出螺旋状金属速度线，无数方孔星币顺轮势化作紫金流光向前倾泻，点缀飞舞红穗；#090a10 背景，底部 22% 留出干净黑底。
```text
Slay-the-Spire style explosive close-up of a massive antique brass Wheel of Fortune astrolabe spinning at high speed, radial spokes erupting with dozens of ancient square-hole star coins transforming into streaking royal indigo-violet and gold light ribbons, crimson tassel whipping in motion, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c07` · 摇扇招财 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c07.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：悬浮静动结合构图：金边紫绸折扇悬停在画面中上区轻摇，扇面带起两道 S 形旋风，卷动细碎星金流沙与微光星币碎屑盘旋上升，朱红扇坠轻摆；#090a10 黑底，底部 22% 保持暗部留白。
```text
Slay-the-Spire style atmospheric close-up of a levitating Chinese folding silk fan with antique brass-gold rims and royal indigo cloud patterns sweeping mid-air, its gust whipping up swirling currents of fine golden star-sand and tiny glowing square-hole coin glints, crimson tassel trailing, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c08` · 天旋地转 (rare / power)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_qwen_c08.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_qwen.jpg`（原档：`美术母版/标准人设参考/ref_qwen.jpg`）
- **中文构图要点**：半身至七分身中心放射构图：千问立足画面中轴偏上，蓝紫长发与玄紫金色中式衣袂随气流飞扬；身后耸立巨大古铜星金命运之轮与交错星轨光环；她手持云纹折扇从容前指点拨星轨，扇尾红穗垂落，底部 22% 为 #090a10 深黑负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing anime heroine with flowing indigo-violet long hair in traditional Chinese violet-gold attire wielding a painted folding fan in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, poised with serene authority in front of a colossal spinning antique brass Wheel of Fortune astrolabe and orbital golden star-tracks, her painted Chinese silk fan with gold cloud embroidery guiding two gleaming square-hole star coins and crimson tassel accents, royal indigo-violet rim lighting on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```

### `qwen_c09` · 顺水推舟 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c09.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：俯斜近景构图：金云纹折扇自右上角轻点水面，墨线刻画的碧蓝星影水波层层荡开，水纹托举一枚古铜方孔星币顺流滑向左前方浅刻圣杯剪影，朱红扇穗点缀角隅；#090a10 黑底，底部 22% 纯净留白。
```text
Slay-the-Spire style poetic close-up of a Chinese folding silk fan with gold cloud embroidery lightly touching dark teal-indigo starry water ripples, concentric liquid waves buoying an ancient square-hole brass star coin across toward an etched brass chalice silhouette, crimson tassel accent, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c10` · 巧手换牌 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c10.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：手部微距特写（严禁出现人脸与全身）：玄紫绣金袖口仅露腕部与白皙修长指尖，双指轻巧夹翻两张带星盘暗纹的牌背；一圈暗蓝星辉与朱红细绳绕腕轮转，#090a10 极黑背景，底部 22% 留出干净暗色负空间。
```text
Slay-the-Spire style dramatic macro close-up of pale porcelain fingertips emerging from an indigo-violet gold-embroidered sleeve cuff, deftly flipping two ornate tarot card backs patterned with brass astrolabe sigils, a ribbon of deep blue starlight and crimson tassel cord coiling around the wrist, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c11` · 借花献佛 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c11.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：Z 字折线爆发构图：下部银边折扇斜挑起四色流光星芒（靛蓝、古金、翠青、朱红），在画面中上区汇聚凝结成一枚锋利耀眼的古铜星轮金印破空下击；粗重黑墨切割阴影，#090a10 黑底，底部 22% 暗部留白。
```text
Slay-the-Spire style high-impact close-up of a silver-rimmed indigo-violet Chinese folding silk fan flicking upward to gather four-hued astral sparks—indigo, antique gold, emerald, and crimson—condensing into a blazing antique brass Wheel of Fortune seal striking downward, crimson tassel trailing, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c12` · 八面玲珑 (uncommon / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c12.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：对称展开特写：华丽紫金折扇于中上区完全展平，扇骨与金线构成八瓣放射星纹；扇面中央清晰倒映出圣杯与方孔星币交叠的古铜徽记，扇柄垂一抹红穗；#090a10 黑底，底部 22% 干净暗色负空间。
```text
Slay-the-Spire style symmetrical close-up of a fully opened Chinese folding silk fan radiating eight etched golden star-petal ribs across the upper frame, its royal indigo-violet silk surface mirroring an interlocking antique brass emblem of a sacred chalice and a square-hole star coin, crimson tassel hanging cleanly above the shadow margin, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c13` · 因果轮转 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_qwen_c13.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：上下镜像冲击构图：中上区古铜命运金轮悬立，下方暗蓝水面清澈倒映出金色圣杯虚影；激荡的水波向前卷出数道锐利的星币光刃与黑墨水花，朱红流苏斜掠；#090a10 黑底，底部 22% 保留纯暗负空间。
```text
Slay-the-Spire style fierce close-up of an antique brass Wheel of Fortune astrolabe hovering over dark starry water that reflects a luminous sacred chalice below, surging waves launching razor-sharp golden square-hole star-coin light blades forward with crimson tassel and indigo ink spray, Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, NO portrait, NO standing figure.
```

### `qwen_c14` · 四象归元 (rare / power)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_qwen_c14.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_qwen.jpg`（原档：`美术母版/标准人设参考/ref_qwen.jpg`）
- **中文构图要点**：庄严中景立绘构图：千问立于中轴，及腰蓝紫长发与玄紫金纹中式裙装衣袂飘摇；轻展金云纹折扇引动靛蓝、古金、碧玉、朱红四色星环同心交织，与背后古铜命运星轮及环绕方孔星币共鸣，底部 22% 留出 #090a10 干净暗色负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing anime heroine with flowing indigo-violet long hair in traditional Chinese violet-gold attire wielding a painted folding fan in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, waist-long hair and embroidered sleeves billowing gracefully as she opens her gold-cloud silk fan to awaken four concentric elemental star-rings—indigo, brass gold, jade, and crimson—resonating around a grand antique brass Wheel of Fortune astrolabe and orbiting square-hole star coins, crimson tassel accents on solid #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```


## 智谱 GLM (`glm` · XI 正义)

### `glm_c01` · 举证 (basic / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c01.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：微距仰角特写，画面中上部置一册摊开的黑白学院法典（封面带 Z 徽记与火漆印轮廓），书页上方浮现由象牙银线条与冰钢蓝星芒构成的银色天平星象；朱红墨迹作为徽印与星轨点缀，整体置于 #090a10 黑曜石纯暗底上，构图留出底部 22% 干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of an open black-and-white academy codex stamped with a Z emblem, luminous silver balance scales forming a geometric constellation sigil hovering directly above its crisp ivory-silver pages, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, crisp ivory-silver highlights, crimson ink accents, and icy steel blue astral rays on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c02` · 量刑 (basic / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c02.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：极强动态斜切特写，一柄刻有精密刻度与 Z 徽记的细长戒尺刃自右上向左下凌空劈落，刃锋泛起冰钢蓝寒光与象牙银高光，背后拖出锐利朱红墨线斩击残影；背景为 #090a10 黑曜石深暗底，底部 22% 保持干净暗色留白，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of a slender calibrated ruler-blade etched with precision measurement notches and a sharp Z emblem slashing diagonally through midair, icy steel blue edge gleam, crisp ivory-silver woodcut highlights, and razor-sharp crimson ink slash streaks in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c03` · 归档 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c03.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：俯视斜角特写，一排象牙银羊皮卷宗按几何索引顺序整齐插进黑银学院书匣中，书匣压印 Z 徽记并垂落朱红火漆印封条，冰钢蓝光束勾勒归档刻度线；背景为 #090a10 黑曜石暗底，底部 22% 留出干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of crisp ivory-silver parchment dossiers neatly slotted in sequential order inside a sleek obsidian-and-silver archive case stamped with a Z emblem and sealed with crimson ink wax seals, icy steel blue indexing light lines in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c04` · 批注 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c04.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：超近景倾斜特写，冰钢蓝金属钢笔尖贴近摊开的黑白法典页缘，凌厉划出锋利折线状朱红墨迹与飞溅墨点，书页呈象牙银质感并带隐约 Z 徽记压纹；#090a10 黑曜石纯暗底，底部 22% 保留干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of a sharp icy steel blue fountain pen nib slicing jagged crimson ink zigzag strokes along the margin of a crisp ivory-silver academy codex page embossed with a Z emblem seal, dynamic ink splatters in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c05` · 群审 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c05.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：中近景对称构图，三枚剑形象牙银金属书签呈扇形对称悬停在暗色审讯桌面与合拢的 Z 徽记法典上方，书签间由冰钢蓝几何丝线相连，末端缀以朱红火漆印流苏；#090a10 黑曜石背景，底部 22% 留出干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of three symmetrical sword-shaped crisp ivory-silver metal bookmarks fanned out and hovering above a dark tabletop and a closed Z-emblem academy codex, linked by icy steel blue geometric threads with crimson ink wax-seal tassels in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c06` · 追诉 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c06.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：纵深透视特写，一柄象牙银细长刻度剑沿着绷紧的冰钢蓝星芒锁链疾刺而过，正中贯穿数页散落的过往卷宗与一枚碎裂的朱红火漆印，纸屑与墨星四散；#090a10 黑曜石背景，底部 22% 保留干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of a slender calibrated ivory-silver rapier piercing straight through fluttering archive evidence sheets along taut icy steel blue starlight chains, shattering a crimson ink wax seal with sharp crimson splatter accents in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c07` · 判例汇编 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c07.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：仰角器物特写，一本厚重的银线装订黑白学院典籍悬空立于黑白极简档案架之间，带 Z 徽记的封面微启、象牙银书页自动翻涌翻动，朱红丝带书签与冰钢蓝法阵光晕环绕其周；#090a10 黑曜石背景，底部 22% 保持干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of a heavy thread-bound black-and-white academy codex stamped with a silver Z emblem levitating and flipping its crisp ivory-silver pages autonomously between stark monochrome archive shelves, crimson ink ribbon bookmarks and icy steel blue aura in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c08` · 终审判决 (rare / attack)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_glm_c08.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_glm.jpg`（原档：`美术母版/标准人设参考/ref_glm.jpg`）
- **中文构图要点**：人物星魂核心构图，严格遵循角色设定参考图：黑长直发、黑白学院制服女主角居于冰钢蓝星环正中，一手托举绽放光辉的 Z 徽记法典，一手执握对称双正义刻度剑（或双持平衡剑刃），头顶悬浮银色天平星象；象牙银强高光配朱红墨线爆发冲击波，#090a10 黑曜石底，底部 22% 留出干净暗色负空间，3:4 竖版无文字边框。
```text
Strictly faithful to the attached character reference sheet, redrawing long straight black-haired anime heroine in crisp black-and-white academy uniform holding a Z-emblem codex and justice blade in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, poised at the center of a rotating icy steel blue astral star ring while wielding dual calibrated justice blades and a radiant open codex beneath hovering silver balance scales, crisp ivory-silver highlights and dramatic crimson ink accents on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```

### `glm_c09` · 封存案卷 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c09.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：斜侧特写，一只庄严的黑白学院机密书盒被象牙银与黑曜石双色丝带交叉紧缚，盒扣正中压印一枚饱满的朱红 Z 徽记火漆印，锁扣边缘泛起冰钢蓝冷冽金属光；#090a10 黑曜石底，底部 22% 留出干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of a confidential black-and-white academy archive box bound tightly with crisscrossing crisp ivory-silver and obsidian ribbons and locked by a bold crimson ink wax seal stamped with a Z emblem, icy steel blue metallic clasp gleam in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c10` · 悬衡一击 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c10.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：悬停蓄势特写，一柄纯白象牙银校准短剑垂直悬停在银色天平砝码链旁，剑身与砝码保持微毫平衡，剑锋蓄满冰钢蓝凛冽寒气，一抹细锐朱红墨线预示即刻斩落的轨迹；#090a10 黑曜石背景，底部 22% 留出干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of a pure crisp ivory-silver calibrated short blade poised in tense suspension beside hanging silver balance scale weights on taut chains, icy steel blue edge tension and a razor-thin crimson ink strike line in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c11` · 跨卷索引 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c11.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：交叉聚焦特写，厚实黑白法典在交叉目录页扇形展开，四枚不同材质的丝带与金属书签（象牙银、朱红、冰钢蓝、黑曜石）同时从四角斜插归位，书页角压印 Z 徽记暗纹与火漆印点缀；#090a10 黑曜石背景，底部 22% 留出干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of a thick black-and-white academy codex fanned open at its cross-index pages, pierced simultaneously from four angles by metallic bookmarks and ribbons in crisp ivory-silver, crimson ink, icy steel blue, and obsidian black, stamped with a Z emblem wax seal in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c12` · 因果勘误 (uncommon / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c12.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：动态重排特写，数张带有朱红批改折线与几何校验符的象牙银法典散页在半空漂浮，受冰钢蓝星光丝线牵引精准回位对齐，旁侧悬有一枚亮起的 Z 徽记火漆印；#090a10 黑曜石背景，底部 22% 保留干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of floating crisp ivory-silver codex sheets marked with bold crimson ink correction slashes and geometric proof sigils snapping back into precise grid alignment along icy steel blue starlight threads beside a glowing Z-emblem wax seal in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c13` · 正义的天平 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_glm_c13.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：庄重对称近景特写，一架古典银色正义天平居中悬立，左盘盛放精雕星盘徽记、右盘承托象牙银校准正义短剑，两盘完美持平；冰钢蓝光晕自支点透出，底座与砝码饰有朱红火漆印；#090a10 黑曜石背景，底部 22% 保持干净暗色负空间，3:4 竖版，严禁出现人脸、肖像或站立人物。
```text
Slay-the-Spire style dramatic close-up of ornate classical silver balance scales held in absolute equilibrium, the left pan cradling an engraved antique astrolabe sigil and the right pan bearing a crisp ivory-silver calibrated justice blade, icy steel blue fulcrum radiance and crimson ink wax-seal counterweights in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, portrait, or standing figure.
```

### `glm_c14` · 法典终校 (rare / attack)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_glm_c14.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_glm.jpg`（原档：`美术母版/标准人设参考/ref_glm.jpg`）
- **中文构图要点**：人物星魂终结演出构图，严格遵循角色设定参考图：黑长直发、黑白学院制服女主角凌厉合上带有 Z 字封扣的黑白学院典籍，伴随封口闭合瞬间，背景天穹万千冰钢蓝与象牙银刻度化作长剑暴雨般垂直斩落，朱红墨浪冲击波迸发；#090a10 黑曜石背景，底部 22% 留出干净暗色负空间，3:4 竖版无文字边框。
```text
Strictly faithful to the attached character reference sheet, redrawing long straight black-haired anime heroine in crisp black-and-white academy uniform holding a Z-emblem codex and justice blade in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, decisively snapping shut the heavy codex locked with a Z-shaped clasp seal as countless luminous calibrated ruler-blades rain downward in crisp ivory-silver and icy steel blue trails with dramatic crimson ink shockwaves, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```


## Grok (`grok` · XV 恶魔)

### `grok_c01` · 恶魔斩斧 (basic / attack) ✅已定稿
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c01.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：特写构图，聚焦右上斜劈而下的巨大暗金X型战斧与黑红哥特蕾丝袖口握柄，斧刃斜贯画面中上部迸溅赤红火星与碎链，底部22%保留纯粹#090a10深黑负空间，严禁出现人脸与全身立绘。
```text
Slay-the-Spire style dramatic close-up of a black-red gothic lace cuff and gloved hand gripping the giant ornate dark-gold X battle-axe mid-swing, crimson-red sparks erupting from the razor-sharp molten antique gold blade edge across dark iron charcoal shadows, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c02` · 违禁护符 (basic / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c02.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：居中微仰特写，一枚刻有羊角恶魔纹与倒五芒星的黑金裂纹星币悬浮于暗铁阴影中，裂隙渗出赤红微光并缠绕断链碎片，底部22%留黑。
```text
Slay-the-Spire style dramatic close-up of a cracked dark iron charcoal and molten antique gold talisman coin engraved with a horned devil emblem and inverted pentagram sigil, faint crimson-red light seeping through jagged fractures beside shattering iron chain links, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c03` · 痛觉回扣 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c03.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：斜对角张力特写，带倒刺赤红发光的铁锁链死死缠绕暗金X战斧长柄并被猛然绷紧，越靠近紧绷处的斧刃越炽亮泛红金，底部22%留黑。
```text
Slay-the-Spire style dramatic close-up of barbed crimson-glowing iron chains coiled taut around the shaft of a giant ornate dark-gold X battle-axe, tension cracks pulsing crimson-red as the molten antique gold axe blade blazes brighter near the straining links, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c04` · 预支代价 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c04.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：俯斜特写，黑红蕾丝袖口将一叠金红筹码推向桌面中央，旁放一张盖有赤红恶魔爪印与倒五芒星火漆的空白星币借据卷轴，底部22%保持暗黑留白。
```text
Slay-the-Spire style dramatic close-up of a black-red gothic lace sleeve pushing stacks of molten antique gold and crimson-red wager chips toward table center beside an unrolled blank pentacle contract scroll stamped with a crimson devil claw-seal and inverted pentagram sigil, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c05` · 嘴硬心狠 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c05.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：紧收防御特写（严格无脸无人像）：一对厚重锐利的黑曜蝙蝠翼在前景交叉合拢成盾，护住后方黑红蕾丝袖口与横架的暗金斧柄，翼缝迸出挑衅般的赤红倒五芒星火花，底部22%留黑。
```text
Slay-the-Spire style dramatic close-up of twin obsidian black bat wings folding tightly inward like a spiked shield in front of black-red gothic lace cuffs and a braced dark-gold battle-axe shaft, sharp crimson-red sparks and an inverted pentagram sigil flashing between the folded wing blades, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c06` · 拆台焚约 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c06.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：高速劈砍瞬间特写，暗金X巨斧刃口将一张悬浮的旧契约卡牌当空一劈为二，纸片断口轰然燃起黑红双色烈焰与破碎锁链，底部22%保持干净暗黑负空间。
```text
Slay-the-Spire style dramatic close-up of a giant ornate dark-gold X battle-axe cleaving an old parchment tarot card cleanly in half mid-air, fierce crimson-red and dark ink flames erupting along the severed card edges amidst shattering iron chains, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c07` · 放纵盛宴 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c07.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：华丽斜俯视特写，铺着黑红哥特蕾丝的长桌一角堆满散落古金星币与倾倒溢出赤红酒液的高脚杯，后方#090a10暗影中舒展巨大蝙蝠翼徽记，底部22%留黑。
```text
Slay-the-Spire style dramatic close-up of a banquet table draped in black-red gothic lace heaped with scattered molten antique gold pentacle coins and toppled goblets spilling crimson-red wine, while stylized bat-wing emblems unfurl from dark iron charcoal shadows behind, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c08` · 魔鬼终约 (rare / power)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_grok_c08.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_grok.jpg`（原档：`美术母版/标准人设参考/ref_grok.jpg`）
- **中文构图要点**：四分之三身动态高潮构图：角色居画面中上部凌空挥动暗金X巨斧斩断上方粗重黑铁锁链，背后巨大的黑金恶魔契约卷轴伴随倒五芒星徽记在#090a10背景中展开，底部22%留暗黑负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing blonde twin-tail anime heroine with gothic crown, black bat wings, crimson-black lace dress, sharp blue eyes, confident fang grin, wielding a giant dark-gold battle-axe in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, slashing upward with her giant ornate dark-gold X battle-axe to sever heavy shattering iron chains beneath an unfurling colossal black-and-gold devil contract scroll marked with inverted pentagram sigils, crimson-red highlights on dark iron charcoal and #090a10 obsidian background, bottom 22% clean dark space, vertical 3:4, no text, no border, no watermark.
```

### `grok_c09` · 狂斧二连 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c09.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：动感交叉斩击特写，沉重暗金X巨斧左右高速回旋，在空中劈出两道呈X型交错的赤红与浓墨裂风弧光，震碎沿途铁链，底部22%留黑。
```text
Slay-the-Spire style dramatic close-up of a heavy giant ornate dark-gold X battle-axe sweeping in a furious figure-eight arc, carving two intersecting crimson-red and bold black-ink slash shockwaves through shattering iron charcoal chains, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c10` · 越界交锋 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c10.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：硬碰硬撞击特写，一枚古金星币在暗金X巨斧锋刃上猛烈震碎，金红碎片四溅并顺势化作数道锐利青色剑风斜掠出画，底部22%保持纯暗负空间。
```text
Slay-the-Spire style dramatic close-up of a molten antique gold pentacle coin shattering cleanly against the blade of a giant ornate dark-gold X battle-axe, bursting into crimson-red sparks and several razor-sharp teal-cyan sword-wind streaks slicing diagonally forward, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c11` · 趁乱打劫 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c11.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：敏捷盗牌动作特写，桌面一枚倒置塔罗牌翻正绽放金红强光的瞬间，黑红哥特蕾丝袖口与戴环手套顺势从桌边迅捷抓走两张新牌，底部22%留黑。
```text
Slay-the-Spire style dramatic close-up of a reversed tarot card flipping upright in a burst of molten antique gold and crimson-red light while a black-red gothic lace cuff and gloved hand swiftly snatch two fresh blank cards off the dark table edge, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c12` · 破戒乱舞 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c12.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：纯武器连斩轨迹特写（严格无脸无人像）：巨型暗金X战斧在半空高速旋转，留下四道重叠交错的赤红古金月牙斧影，伴随飞舞的黑红蕾丝飘带与崩断铁链，底部22%留黑。
```text
Slay-the-Spire style dramatic close-up of a giant ornate dark-gold X battle-axe whirling mid-air through four overlapping crimson-red and molten antique gold crescent afterimage slash arcs, trailing fluttering black-red gothic lace ribbons and shattering iron chains, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c13` · 跨界赃款 (uncommon / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_grok_c13.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：低角度局部藏宝特写（严格无脸）：黑红哥特蕾丝裙摆下摆被撩起一角，露出暗藏的半截星芒雕花短剑与一捧流光溢彩的古金星币，底部22%保持干净暗黑。
```text
Slay-the-Spire style dramatic close-up of the swept lower hem of a crimson-black gothic lace skirt revealing a borrowed star-pommel short sword beside a gleaming handful of molten antique gold pentacle coins resting on dark iron charcoal stone, in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut style, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `grok_c14` · 乱世掀桌 (rare / power)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_grok_c14.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_grok.jpg`（原档：`美术母版/标准人设参考/ref_grok.jpg`）
- **中文构图要点**：高张力狂气全场构图：角色居画面中上部肆意大笑、单肩扛着暗金X巨斧并一脚踹翻占卜牌桌，桌上的古金星币、宝剑与裂牌漫天飞舞，黑蝠翼张开，底部22%留干净暗黑负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing blonde twin-tail anime heroine with gothic crown, black bat wings, crimson-black lace dress, sharp blue eyes, confident fang grin, wielding a giant dark-gold battle-axe in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, laughing wildly while resting her giant ornate dark-gold X battle-axe over one shoulder and kicking over a wooden divination table, sending molten antique gold pentacle coins, steel swords, shattering iron chains, and crimson sparks flying across the #090a10 obsidian air, bottom 22% clean dark space, vertical 3:4, no text, no border, no watermark.
```


## 小 DeepSeek (`deepseek` · XVII 星星)

### `deepseek_c01` · 鲸尾拍水 (basic / attack) ✅已定稿
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c01.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：特写深蓝鲸尾高扬猛拍黑曜石水面，尾根系蓝白蕾丝女仆缎带；天蓝冰水浪、纯白浪沫与含浅古金色星光的发光水滴向四周炸裂；粗黑木刻线割裂高反差暗影，底部 22% 留纯黑负空间，无任何人物正脸或全身立绘。
```text
Slay-the-Spire style dramatic close-up of a sleek dark-blue whale tail accented with a blue-and-white frilled maid apron ribbon at its base, arcing high and slapping down onto dark water to unleash bursting cerulean ice-blue waves, crisp white froth, and glowing starry water droplets dusted with pale antique gold stars, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c02` · 掌心水滴 (basic / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c02.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：仅切取蓝白花边袖口与深蓝衣袖伸出的双手掌心特写，掌中托起一颗内部折射浅古金色星芒的天蓝清澈水滴，四周环绕细碎白沫微光；以粗黑墨线勾勒明暗三色块，底部 22% 留纯黑负空间，不出现人脸或全身像。
```text
Slay-the-Spire style dramatic close-up of cupped hands emerging from blue-and-white frilled maid cuffs and navy sleeves, gently cradling a luminous cerulean ice-blue water droplet glowing with pale antique gold starlight inside and rippling crisp white froth motes, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c03` · 澄波洗刷 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c03.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：对角线动势特写：蓝白花边袖口握持绑有蓝白缎带的水晶拖把横扫挥击，掀起天蓝澄澈巨浪、脆白水花与星光水滴，木刻张力线强化打击感；底部 22% 留纯黑负空间，严禁出现人脸与立绘。
```text
Slay-the-Spire style dramatic close-up of a blue-and-white frilled maid cuff swinging a crystal-headed mop tied with crisp blue-and-white satin ribbons in a fierce diagonal sweep, whipping up a surging crest of cerulean ice-blue water, crisp white froth, and glowing starry water droplets with pale antique gold stars, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c04` · 星泉补给 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c04.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：聚焦精致银质茶托与倾斜的银圣杯特写，蓝白花边袖口轻扶托盘边缘，杯中倾倒出混着浅古金星辉的天蓝圣泉弧流与星光水滴；高对比木刻硬影，底部 22% 留纯黑负空间。
```text
Slay-the-Spire style dramatic close-up of an ornate silver tea tray steadied by a blue-and-white frilled maid cuff, holding a tilted silver chalice pouring a shimmering ribbon of cerulean ice-blue spring water filled with glowing starry water droplets, crisp white froth, and pale antique gold stars, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c05` · 轻快整理 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c05.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：俯斜角手部与道具特写：蓝白花边袖口与围裙边上方，灵巧双手正将散落的古金色星图塔罗牌迅速码齐成叠，牌间带起天蓝水光轨迹与星芒水滴；底部 22% 留纯黑负空间，绝不露脸或全身。
```text
Slay-the-Spire style dramatic close-up of nimble hands in blue-and-white frilled maid cuffs above a crisp blue-and-white frilled maid apron edge, briskly gathering scattered pale antique gold star-chart tarot cards into a neat upright stack as cerulean ice-blue trails and glowing starry water droplets arc around the cards, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c06` · 微光涟漪 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c06.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：极近距离纵向构图：一颗星光水滴自蓝白花边袖口下方坠落击中黑曜石水面，骤然炸散成一圈圈锐利的天蓝新月形水刃、白沫环纹与古金星火；底部 22% 留纯黑负空间，无人物面部或立绘。
```text
Slay-the-Spire style dramatic close-up of a single glowing starry water droplet plunging past a blue-and-white frilled maid cuff and bursting into concentric razor-sharp cerulean ice-blue crescent water blades, crisp white froth rings, and pale antique gold star sparks, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c07` · 星露永动 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c07.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：中心对称道具特写：悬浮银圣杯被两道斜交旋转的浅古金星环星盘环绕，天蓝清泉与星光水滴化作双股光流在杯口与底座间上下往复闭环；底部 22% 留纯黑负空间，纯粹器物构图。
```text
Slay-the-Spire style dramatic close-up of a levitating silver chalice framed by twin spinning pale antique gold star-ring astrolabes, with two continuous arcs of cerulean ice-blue liquid, crisp white froth, and glowing starry water droplets circulating endlessly from top rim to base and back, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c08` · 希望满溢 (rare / power) ✅已定稿
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_deepseek_c08.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_deepseek_mini.jpg`（原档：`美术母版/标准人设参考/ref_deepseek_chibi.png`）
- **中文构图要点**：严格依据设定图比例绘制小 DeepSeek（蓝绿发、鲸耳鳍、海军蓝白花边女仆装、鲸尾）：她张开双臂仰迎苍穹，七颗呼应「星星」大阿卡纳的浅古金星倾泻天蓝星辉水瀑与星光水滴入海，底部 22% 留纯黑负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing compact stylized anime whale-maid heroine strictly matching the attached reference proportions, with blue-teal hair, whale-ear fins, frilled navy-white maid dress with whale emblem, and sleek whale tail in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, opening both arms wide toward the sky as seven radiant pale antique gold eight-pointed stars pour cascading streams of cerulean ice-blue starlight, glowing starry water droplets, and crisp white froth into a swirling celestial sea around her, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```

### `deepseek_c09` · 星盘拭尘 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c09.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：俯视斜切手部与器物特写：蓝白花边袖口持蓝白蕾丝手帕擦拭古金色星币星盘，铜盘镜面映出微型星币塔罗牌影与天蓝星光水点；底部 22% 留纯黑负空间，严禁露脸与站姿人物。
```text
Slay-the-Spire style dramatic close-up of a hand in a blue-and-white frilled maid cuff polishing a gleaming pale antique gold star-coin astrolabe disc with a crisp blue-and-white lace handkerchief, its mirror-bright brass face reflecting small luminous tarot card silhouettes and cerulean ice-blue starry water droplets, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c10` · 落星飞溅 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c10.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：高速撞击构图：天蓝浪花与脆白水沫卷起一枚旋转闪亮的古金色星币，笔直轰向画面斜方的逆位暗色塔罗牌面，沿途拖曳星光水滴与墨色速度线；底部 22% 留纯黑负空间，无人物面孔与全身。
```text
Slay-the-Spire style dramatic close-up of a surging cerulean ice-blue wave splash and crisp white froth hurling a spinning radiant pale antique gold star-coin directly into an inverted dark tarot card face, trailing glowing starry water droplets and sharp kinetic ink slashes, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c11` · 祈愿灵泉 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c11.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：泉池特写：雕花银石多层许愿喷泉盛满天蓝灵泉，一枚古金星币投入水面瞬间激起金色镶边同心涟漪、白沫与升腾的星光水滴；粗黑木刻线条塑造质感，底部 22% 留纯黑负空间，无人物。
```text
Slay-the-Spire style dramatic close-up of an ornate carved silver and stone wishing fountain basin filled with cerulean ice-blue water as a single pale antique gold star-coin drops into the pool, sending out luminous gold-edged concentric ripples, crisp white froth, and rising glowing starry water droplets, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c12` · 银勺引流 (uncommon / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c12.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：精密器物联动特写：蓝白花边袖口持银色糖浆勺，自银茶托旁将天蓝液流与星光水滴沿弧形轨道精确引向古金色星币天平秤盘；底部 22% 留纯黑负空间，严禁人脸与立绘。
```text
Slay-the-Spire style dramatic close-up of a blue-and-white frilled maid cuff tilting a silver syrup spoon over a silver tea tray to guide a slender stream of cerulean ice-blue liquid and glowing starry water droplets along a curving track into the pans of a pale antique gold star-coin balance scale, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c13` · 星砂齐鸣 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_deepseek_c13.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：横向群攻浪潮特写：裹挟万千古金色闪烁星砂与星光水滴的天蓝巨浪和脆白浪沫排山倒海横扫一排倾倒碎裂的逆位暗色塔罗牌；底部 22% 留纯黑负空间，无人物脸部与立绘。
```text
Slay-the-Spire style dramatic close-up of a sweeping cerulean ice-blue tidal crest crowned with crisp white froth lifting thousands of glittering pale antique gold star-sand motes and glowing starry water droplets as it crashes across a row of toppling inverted dark tarot cards, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face, no portrait, no standing figure.
```

### `deepseek_c14` · 星河循环 (rare / power)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_deepseek_c14.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_deepseek_mini.jpg`（原档：`美术母版/标准人设参考/ref_deepseek_chibi.png`）
- **中文构图要点**：严格依据设定图比例绘制小 DeepSeek：她立于古金星币、银茶托纹样与天蓝水流环绕的同心星轨中心，双手倾倒双银水壶，让星河水光绕鲸尾循环不息；底部 22% 留纯黑负空间。
```text
Strictly faithful to the attached character reference sheet, redrawing compact stylized anime whale-maid heroine strictly matching the attached reference proportions, with blue-teal hair, whale-ear fins, frilled navy-white maid dress with whale emblem, and sleek whale tail in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, poised at the center of concentric pale antique gold celestial orbits ringed by floating star-coins and silver tea tray motifs, tilting two ornate silver pitchers with both hands to pour twin starry cerulean ice-blue water and crisp white froth rivers into an endless orbital loop around her sleek whale tail, #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```


## Kimi (`kimi` · XVIII 月亮)

### `kimi_c01` · 月影涟漪 (basic / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c01.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：俯斜视特写黑曜石般深暗月夜水面，中央银白同心波纹向四周扩散并泛起冷冽月光青水花，波纹外缘浮现锋利的银色 K 形徽记与弯月印记；水面下暗涌深海月光漩涡，顶部保留微弱冷银高光，底部 22% 留作纯黑 #090a10 负空间，无人物面部或立绘。
```text
Slay-the-Spire style dramatic close-up of liquid water ripples on a dark moonlit surface, luminous pearl-silver and moonlight cyan concentric rings expanding outward with an etched silver K-sigil and crescent moon crest emerging along the outer wave rim above a faint swirling deep-sea moonlit vortex, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c02` · 深蓝帷幕 (basic / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c02.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：中近景聚焦如水波般垂坠涌动的深蓝星纱帷幕与礼裙下摆褶皱，织物边缘勾勒珍珠银与月光青高光，衣料折光间映出一轮静谧银色弯月徽记，形成守护屏障意象；底部 22% 自然融入 #090a10 纯黑暗部负空间，严禁出现人物头肩或站姿。
```text
Slay-the-Spire style dramatic close-up of a flowing dark-blue silk veil and midnight sapphire starry gown hem cascading like ocean waves, crisp folds catching luminous pearl-silver and moonlight cyan highlights while framing a serene crescent moon crest woven into the trim, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c03` · 暗流涌动 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c03.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：上下切面特写：顶部为平静深暗海面与细微月影，中段水下猛然汇聚高速旋转的银蓝深海漩涡与数道弧形压缩水刃蓄势突刺，强对比粗黑木刻线表现水体冲击张力，底部 22% 保持干净 #090a10 深黑负空间。
```text
Slay-the-Spire style dramatic close-up cross-section of a calm obsidian sea surface above a lethal swirling deep-sea moonlit vortex, razor-sharp curved liquid water blades in luminous pearl-silver and moonlight cyan coiling upward beneath a faint crescent moon crest reflection, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c04` · 弦月微澜 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c04.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：居中竖向特写一只刻有细微 K 印的银质圣杯上半部，正上方悬停一弯细长冷银新月，一滴晶莹月光青水珠自月尖垂直坠落杯中激起微澜，视觉重心位于画面中上部，底部 22% 渐隐为纯净 #090a10 负空间。
```text
Slay-the-Spire style dramatic close-up of a slender luminous pearl-silver crescent moon crest suspended directly over an engraved silver ritual chalice bearing a subtle K-sigil, a single radiant moonlight cyan liquid droplet falling from the moon tip into swirling water inside the rim, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c05` · 沉眠潮声 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c05.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：斜向特写一枚受月光照映的深水螺旋螺壳，螺身刻有弯月印记，周遭缠绕幽蓝幻雾与半透明深蓝丝纱般的声波涟漪，传递沉眠防护与潮声催眠感，底部 22% 为完整 #090a10 暗影留白。
```text
Slay-the-Spire style dramatic close-up of a sculpted deep-sea spiral conch shell bathed in moonlight cyan glow, inlaid with a silver crescent moon crest and wrapped in drifting midnight sapphire mist and dark-blue silk veil ribbons echoing slumbering tides, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c06` · 银白朔望 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c06.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：高对比广角特写：上部夜空中珍珠银满月与月光青新月交叠形成双月朔望奇景，广阔黑曜石海面随之掀起向四面八方席卷的银白巨浪与飞沫，突出全场打击气势，底部 22% 过渡为深黑 #090a10 负空间。
```text
Slay-the-Spire style dramatic close-up of twin overlapping moons—one luminous pearl-silver, one moonlight cyan—reflected across a vast night sea as sweeping silver-white tidal crests and swirling deep-sea moonlit vortex spray surge outward in all directions, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c07` · 月盈汐律 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c07.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：居中对称特写一枚随月相旋转的深蓝潮汐星盘，外环分布月相刻度并伴随月光青流光轨迹，星盘正中央嵌着发亮的银色 K 印，展现持续运转的秩序感，底部 22% 保持纯净 #090a10 暗部负空间。
```text
Slay-the-Spire style dramatic close-up of an intricate rotating silver K-sigil astrolabe in midnight sapphire metal and luminous pearl-silver, concentric lunar phase rings and crescent moon crest pointers orbiting a glowing central K-sigil above subtle tidal ripples, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c08` · 苍蓝月蚀 (rare / skill)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_kimi_c08.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_kimi.jpg`（原档：`美术母版/标准人设参考/ref_kimi.jpg`）
- **中文构图要点**：中上四分之三构图：保持参考图白银长发、深蓝月纹 K 印晚礼服形象不变，主体立于巨大深蓝月蚀光环剪影前；指尖轻落处，珍珠银与月光青的深海月光漩涡与巨浪瞬间漫溢礼裙四周，底部 22% 留作干净 #090a10 暗色负空间，竖版 3:4 无字无框。
```text
Strictly faithful to the attached character reference sheet, redrawing silver-white long-haired anime heroine in deep midnight-blue evening gown with crescent moon and K-crest motifs in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, upper three-quarters composition standing silhouetted before a colossal midnight sapphire and moonlight cyan lunar eclipse halo, as her graceful fingertip lowers, a surging swirling deep-sea moonlit vortex and luminous pearl-silver tidal wave erupt around her dark-blue silk veil and gown hem, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```

### `kimi_c09` · 静湖潜锋 (common / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c09.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：静谧与锋芒对比的切面特写：上方暗黑镜面深湖倒映一轮孤寂弯月，湖水下方潜藏一道斜指水面的银青色寒锋刃尖，水体周围泛起蓄势微光，底部 22% 留出完整 #090a10 深暗负空间。
```text
Slay-the-Spire style dramatic close-up of a still obsidian mirror-lake reflecting a solitary luminous pearl-silver crescent moon crest above, while just beneath the glassy water gleams a hidden razor-sharp silver-cyan weapon blade poised upward in ambush, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c10` · 镜月守望 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c10.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：微俯拍特写一只雕有弯月纹饰的深银占卜水盆，镜面水波中映出双层重叠月亮与星盘星象连线倒影，边缘点缀月光青冷光，呈现静观蓄势与占卜意象，底部 22% 收束于干净 #090a10 负空间。
```text
Slay-the-Spire style dramatic high-angle close-up of an ornate silver scrying basin etched with crescent moon crest motifs, mirror-calm liquid inside reflecting overlapping luminous pearl-silver moons, constellation lines, and a subtle silver K-sigil astrolabe ring, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c11` · 渡津之水 (common / skill)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c11.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：居中特写漂浮在幽暗渡口水面上的银色圣杯，杯中清澈发亮的月光青清泉微微满溢并射出指引航向的星辉细线，周围轻绕深蓝丝纱雾气，底部 22% 保留纯黑 #090a10 暗影负空间。
```text
Slay-the-Spire style dramatic close-up of a luminous pearl-silver ferryman chalice floating over dark moonlit ferry ripples, pure moonlight cyan spring water gently overflowing from its rim with starlight compass beams guiding across a trailing dark-blue silk veil and subtle K-sigil engraving, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c12` · 无声汐斩 (uncommon / attack)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c12.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：强斜向动势特写：漆黑夜潮骤然跃起并凝结成一道硕大锐利的弯月弧形水刃，以高对比粗黑木刻刀锋质感静默斩裂半透明幽蓝幻雾与水花，底部 22% 为纯净 #090a10 负空间。
```text
Slay-the-Spire style dramatic diagonal close-up of a midnight sapphire tidal surge snapping into a sweeping crescent moon crest blade of razor-sharp luminous pearl-silver and moonlight cyan liquid water, silently slicing through shattered illusionary mist ribbons, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c13` · 晦月澄明 (uncommon / power)
- **类别**：【招式/器物木刻 · 禁人脸】 ｜ **保存文件名**：`raw_kimi_c13.png`
- **参考附图**：无（清空参考图槽位后生图）
- **中文构图要点**：仰视居中特写一轮拨开重重暗蓝丝纱薄雾的澄明珍珠银满月，月轮周遭浮现清晰闪烁的银色 K 形星纹与星盘刻度，表现净化澄明后的力量感，下半部及底部 22% 渐变为深沉 #090a10 夜空负空间。
```text
Slay-the-Spire style dramatic close-up of a radiant luminous pearl-silver full moon parting curtains of midnight sapphire mist and dark-blue silk veil clouds, crisp glowing silver K-sigil astrolabe glyphs and lunar constellation marks shining clearly along the halo, rendered in Rider-Waite-Smith 1909 x Persona 5 Royal bold black ink woodcut, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark, STRICTLY NO face/portrait/standing figure.
```

### `kimi_c14` · 渊海归寂 (rare / skill)
- **类别**：【稀有大招 · 需传参考图】 ｜ **保存文件名**：`raw_kimi_c14.png`
- **参考附图**：`美术母版/标准人设参考/upload_lite/ref_kimi.jpg`（原档：`美术母版/标准人设参考/ref_kimi.jpg`）
- **中文构图要点**：中上四分之三构图：忠实参考图白银长发、深蓝晚礼服与弯月 K 印设计，主体舒展地沉入无声星海深渊，长发与深蓝星纱如墨带向四周轻盈飘散，周围万千珍珠银与月光青水波归于同心澄明，底部 22% 留作干净 #090a10 暗色负空间，竖版 3:4 无字无框。
```text
Strictly faithful to the attached character reference sheet, redrawing silver-white long-haired anime heroine in deep midnight-blue evening gown with crescent moon and K-crest motifs in Persona 5 Royal bold black-ink three-tone cel woodcut meets 1909 Rider-Waite-Smith tarot print style, upper three-quarters composition suspended gracefully sinking into a silent starry abyssal sea, silver-white hair and dark-blue silk veil drifting weightlessly like ink ribbons while countless luminous pearl-silver and moonlight cyan ripples settle into tranquil concentric clarity beneath a glowing crescent moon crest and faint silver K-sigil astrolabe halo, midnight sapphire, luminous pearl-silver, moonlight cyan palette on #090a10 obsidian background, bottom 22% clean dark negative space, vertical 3:4, no text, no border, no watermark.
```

