# 维护者用：把梦天语活档案（中文文件名）同步进 skills/nakthu-translate/archive/ 快照（ASCII 文件名）。
# 注：含中文弯引号的键用单引号；PowerShell 把 “ ” 当作双引号。
# 快照用 ASCII 名，是因为 Claude Chat 的 skill 上传不接受含中文的 zip 路径。
# 每次同步先清空快照的 language\，再照下表重拷，表里没有的旧文件不会留下。
# 用法：powershell -ExecutionPolicy Bypass -File .\tools\sync_archive.ps1 -Source "F:\金盘\Nakthu"
param(
  [Parameter(Mandatory = $true)][string]$Source
)
$ErrorActionPreference = "Stop"
$lang = Join-Path $Source "language"
if (-not (Test-Path -LiteralPath (Join-Path $lang "梦天语词典.md"))) { throw "$Source 下没有 language\梦天语词典.md" }
$dst = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\skills\nakthu-translate\archive\language"))
if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force }
New-Item -ItemType Directory -Force -Path "$dst\_grammar_book", "$dst\literature" | Out-Null

# 活档案中文名 -> 快照 ASCII 名（相对 language\）
$map = [ordered]@{
  "梦天语分级词典.md"                                   = "graded-dictionary.md"
  "梦天语词典.md"                                       = "dictionary.md"
  "汉字—梦天语词典.md"                                  = "han-dictionary.md"
  "临时词账.md"                                         = "provisional-ledger.md"
  "梦天语语言概况.md"                                   = "overview.md"
  "梦天语文体学手册.md"                                 = "stylistics-handbook.md"
  "梦天语文体示例集.md"                                 = "register-samples.md"
  "梦天语寒暄与应对语定稿.md"                           = "greetings.md"
  "动词的收尾.md"                                       = "verb-endings.md"
  "梦天语十课通稿.md"                                   = "ten-lessons.md"
  "梦天语绪论课.md"                                     = "intro-lesson.md"
  "梦天语笑话集.md"                                     = "jokes.md"
  "《字钥》梦天语语法口诀.md"                           = "key-to-words.md"
  "梦天语（Nakthu）：一门旨在加速人类进步的造语.md"     = "main-book.md"
  "梦天语（Nakthu）文学与翻译汇编【上册】.md"           = "compendium.md"
  "_grammar_book\梦天语词法手册.md"                     = "_grammar_book\grammar-handbook.md"
  # 文库三十四篇，英文名与网站 read/ 下各页相同
  "literature\Surround Us Lord_梦天语译.md"             = "literature\surround_us_lord.md"
  "literature\サバ缶_梦天语译.md"                       = "literature\canned_mackerel.md"
  "literature\义勇军进行曲_梦天语译.md"                 = "literature\march_of_the_volunteers.md"
  "literature\事化能走多远_梦天语语法探索.md"           = "literature\the_limits_of_nominalization.md"
  "literature\冰糖葫芦_梦天语译.md"                     = "literature\candied_hawthorn.md"
  "literature\北大荒人的歌_梦天语译.md"                 = "literature\song_of_the_great_northern_wilderness.md"
  "literature\夜空中最亮的星_梦天语译.md"               = "literature\brightest_star_in_the_night_sky.md"
  "literature\大鱼_梦天语译.md"                         = "literature\big_fish.md"
  "literature\家后_梦天语译.md"                         = "literature\my_lifelong_companion.md"
  "literature\废青_梦天语译.md"                         = "literature\lost_youth.md"
  "literature\强军战歌_梦天语译.md"                     = "literature\battle_song_of_a_strong_army.md"
  "literature\慌啥子嘛_梦天语译.md"                     = "literature\why_the_rush.md"
  "literature\我与自身_梦天语语料.md"                   = "literature\myself_and_i.md"
  "literature\敢爱敢做_梦天语译.md"                     = "literature\dare_to_love_dare_to_act.md"
  'literature\智慧经典《观照》（« gā »）.md'            = "literature\contemplation.md"
  "literature\桥与四种知_梦天语译.md"                   = "literature\the_bridge_and_four_ways_of_knowing.md"
  "literature\梦天语哲学三层句.md"                      = "literature\three_levels_of_philosophical_expression.md"
  "literature\梦天语哲理句辑.md"                        = "literature\philosophical_fragments.md"
  'literature\梦天语（Nakthu）文体介绍之“浮艳风”.md'   = "literature\the_ornate_style.md"
  "literature\沉迷手机的人_梦天语译.md"                 = "literature\a_life_on_the_phone.md"
  "literature\老地方_梦天语译.md"                       = "literature\the_old_place.md"
  "literature\至圣先师歌_梦天语译.md"                   = "literature\hymn_to_confucius.md"
  "literature\般若波罗蜜多心经_梦天语白话文改编.md"     = "literature\heart_sutra_in_plain_language.md"
  "literature\般若波罗蜜多心经_梦天语译.md"             = "literature\heart_sutra.md"
  "literature\英语中的使役动词_梦天语译.md"             = "literature\english_causative_verbs.md"
  "literature\萤火虫_梦天语译.md"                       = "literature\fireflies.md"
  "literature\遇到_梦天语译.md"                         = "literature\encounter.md"
  "literature\道_梦天语哲学经典选段（原创）.md"         = "literature\the_way.md"
  "literature\论当下的年轻人_梦天语学术散文（原创）.md"   = "literature\on_the_young_of_today.md"
  "literature\野外急救与突发状况行动_梦天语译.md"       = "literature\wilderness_first_aid.md"
  "literature\雨中的故事_梦天语译.md"                   = "literature\a_story_in_the_rain.md"
  "literature\静女_梦天语译.md"                         = "literature\the_quiet_maiden.md"
  "literature\顿入乾坤_梦天语译.md"                     = "literature\suddenly_in_heaven_and_earth.md"
  "literature\鱼歌_梦天语译.md"                         = "literature\song_of_the_fish.md"
}
$missing = 0
foreach ($k in $map.Keys) {
  $from = Join-Path $lang $k
  if (-not (Test-Path -LiteralPath $from)) { Write-Warning "缺少 $from，跳过"; $missing++; continue }
  Copy-Item -Force -LiteralPath $from -Destination (Join-Path $dst $map[$k])
}
# 文库里表上没有的新篇目，提醒维护者补进上表
$known = $map.Keys | Where-Object { $_ -like "literature\*" } | ForEach-Object { Split-Path $_ -Leaf }
Get-ChildItem -LiteralPath (Join-Path $lang "literature") -Filter *.md | Where-Object { $known -notcontains $_.Name } |
  ForEach-Object { Write-Warning "文库有新篇目未列入映射表：$($_.Name)" }
Write-Host "已同步到 $dst （$($map.Count - $missing) 个文件）"
Write-Host "记得更新 archive\README.md 的快照日期，再 git commit。"
