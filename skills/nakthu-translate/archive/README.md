# archive · 梦天语档案快照 / Nakthu archive snapshot

本目录是 `nakthu-translate` 自带的**梦天语档案快照**，让 skill 自足，不依赖外部文件。
This directory is the **self-contained snapshot of the Nakthu archive** bundled with the skill.

- 快照日期 / Snapshot: 2026-12-19
- 来源 / Source: 创制者的活档案 `language/`（《词典》8,687 条，《分级词典》从中选 1,713 条，《汉字—梦天语词典》6,763 个字头）
- 项目主页 / Project site: <https://rcswex.github.io/nakthu/>

| 文件 | 内容 |
|---|---|
| `language/_grammar_book/grammar-handbook.md`（梦天语词法手册） | 词法手册：成熟梦天语的最新语法（权威） |
| `language/dictionary.md`（梦天语词典） | 词典 |
| `language/graded-dictionary.md`（梦天语分级词典） | 分级词典（十级） |
| `language/han-dictionary.md`（汉字—梦天语词典） | 按汉字查译词 |
| `language/main-book.md`（梦天语（Nakthu）：一门旨在加速人类进步的造语） | 主书 |
| `language/compendium.md`（梦天语（Nakthu）文学与翻译汇编【上册】） | 文学与翻译汇编 |
| `language/stylistics-handbook.md`（梦天语文体学手册）· `register-samples.md`（文体示例集） | 文体的读法与例文 |
| `language/overview.md`（语言概况）· `greetings.md`（寒暄与应对语定稿）· `verb-endings.md`（动词的收尾） | 概况、寒暄、动根与收尾 |
| `language/ten-lessons.md`（十课通稿）· `intro-lesson.md`（绪论课）· `provisional-ledger.md`（临时词账） | 教材；词账是第九课供试读的二十六个音节 |
| `language/key-to-words.md`（《字钥》梦天语语法口诀）· `jokes.md`（梦天语笑话集） | 口诀与注疏；笑话二十则 |
| `language/literature/` | 文库三十四篇，见下表 |

### 文库 / Library

文件名与项目网站 `read/` 下各页相同。 File names match the pages under `read/` on the project site.

| 文件 | 篇名 |
|---|---|
| `a_life_on_the_phone.md` | 沉迷手机的人 |
| `a_story_in_the_rain.md` | 雨中的故事 |
| `battle_song_of_a_strong_army.md` | 强军战歌 |
| `big_fish.md` | 大鱼 |
| `brightest_star_in_the_night_sky.md` | 夜空中最亮的星 |
| `candied_hawthorn.md` | 冰糖葫芦 |
| `canned_mackerel.md` | サバ缶 |
| `contemplation.md` | 智慧经典《观照》（« gā »） |
| `dare_to_love_dare_to_act.md` | 敢爱敢做 |
| `encounter.md` | 遇到 |
| `english_causative_verbs.md` | 英语中的使役动词 |
| `fireflies.md` | 萤火虫 |
| `heart_sutra.md` | 般若波罗蜜多心经 |
| `heart_sutra_in_plain_language.md` | 般若波罗蜜多心经（白话文改编） |
| `hymn_to_confucius.md` | 至圣先师歌 |
| `lost_youth.md` | 废青 |
| `march_of_the_volunteers.md` | 义勇军进行曲 |
| `my_lifelong_companion.md` | 家后 |
| `myself_and_i.md` | 我与自身（语料） |
| `on_the_young_of_today.md` | 论当下的年轻人（学术散文，原创） |
| `philosophical_fragments.md` | 梦天语哲理句辑 |
| `song_of_the_fish.md` | 鱼歌 |
| `song_of_the_great_northern_wilderness.md` | 北大荒人的歌 |
| `suddenly_in_heaven_and_earth.md` | 顿入乾坤 |
| `surround_us_lord.md` | Surround Us Lord |
| `the_bridge_and_four_ways_of_knowing.md` | 桥与四种知 |
| `the_limits_of_nominalization.md` | 事化能走多远（语法探索） |
| `the_old_place.md` | 老地方 |
| `the_ornate_style.md` | 文体介绍之“浮艳风” |
| `the_quiet_maiden.md` | 静女 |
| `the_way.md` | 道（哲学经典选段，原创） |
| `three_levels_of_philosophical_expression.md` | 梦天语哲学三层句 |
| `why_the_rush.md` | 慌啥子嘛 |
| `wilderness_first_aid.md` | 野外急救与突发状况行动 |

## 说明 / Notes

- 文件名用 ASCII：Claude Chat 上传 zip 时会拒绝含中文的路径。作者的活档案用中文文件名，`nakthu_lex.py` 两种都认；`tools/sync_archive.ps1` 负责改名同步。
  File names are ASCII because Claude Chat rejects zip paths with non-ASCII characters. The author's live archive uses Chinese names; `nakthu_lex.py` accepts both.

- 这是**快照**。活档案若更新，用仓库根目录的 `tools/sync_archive.ps1` 重新同步；或设环境变量 `NAKTHU_ROOT` 指向活档案，skill 会优先用它。
  This is a snapshot. To refresh it use `tools/sync_archive.ps1`, or point `NAKTHU_ROOT` at the live archive (it takes precedence).
- 档案内部偶有指向其他工作稿的引用（如“见某某定稿”），快照里可能没有那份文件；以本目录内的词法手册、词典为准。
- 不要手改本目录里的文件；改动应回到活档案，再同步。
- 许可 / License：本仓库整体采用 MIT 许可证，见根目录 `LICENSE`，档案快照在内。 The whole repository, this snapshot included, is under the MIT licence (see `LICENSE` at the repo root).
