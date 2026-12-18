# BotHocTap

[Tiếng Việt](README.vi.md) · English

A personal Telegram assistant that runs **on your own Windows PC**. It answers questions from your course material, finds and sends files, keeps a to-do list and a debt ledger, sends timed reminders, summarizes videos and documents for study, and asks a machine in Vietnam to download TikTok clips and send them back to Telegram. Everything works from your phone and spends as few Claude tokens as possible.

The bot serves **one owner**. Other people who log in with the password get the study features only.

> A personal project the author uses daily. Remote Control (`/dira`) and the OBS button are new and have not been tested on real Telegram yet. Step-by-step usage (Vietnamese): [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md).

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration (.env)](#configuration-env)
- [Commands](#commands)
- [Scheduled jobs](#scheduled-jobs)
- [Security model](#security-model)
- [Personal data](#personal-data)
- [Project layout](#project-layout)
- [Known limitations](#known-limitations)
- [Other docs](#other-docs)

## Features

| Area | Features |
|---|---|
| Study | Q&A from course files (with sources, a match level and a save-to-wiki button); ask with a photo of a problem; `/find` files by name and send them; `/conspect` explains in Vietnamese and writes a Russian conspect; `/notebook` talks straight to NotebookLM; a daily Russian lesson |
| Research | `/nghiencuu`: summarize YouTube videos (Gemini, NotebookLM or Claude), read articles and files along with you, score AI Agent repos on GitHub; 🛠 checks whether your projects already use the idea, 🚀 plans a rollout from your real Claude token usage |
| Wiki | `/capnhat` lets Claude ingest notes into an Obsidian wiki and ask you in chat; contradictions are resolved with buttons; weekly refresh |
| Tasks and money | `/viec` tasks with deadlines, Urgent, Important and Later labels, morning and night reminders, a postpone button; a debt ledger in plain words («Bình nợ 13k») |
| Computer | `/find` and `/open` across the whole drive (owner); `/screen`, `/status`; `/agent` asks Claude to find files in plain words; `/dira` starts Remote Control so you can drive Claude Code from the Claude app; `/obs` stops an OBS recording remotely; `/tatbot` shuts the bot down before you power off |
| Lecture videos | New OBS recordings in course folders are split into slide PDFs and audio (no AI); the audio goes to NotebookLM |
| TikTok | Paste or forward a link; a machine in Vietnam downloads it with yt-dlp and sends the clip back; a forum group with one topic per friend, clips numbered «Clip 3/12», a heart reaction marks where you stopped replying, `/tiep` jumps back |
| Google Drive | Upload found files to Drive (☁ button after `/find`, or via `/agent`) |
| YouTube | A daily 10:00 channel stats table with a short comment; YouTube Analytics numbers and content ideas if you log in |
| Connectivity | Loss and return of the Telegram connection is reported (tray icon on the PC, a message when it comes back); can route through a Cloudflare relay (`TELEGRAM_RELAY`) |

## How it works

```
Telegram ──► bot (python-telegram-bot, polling, runs in the system tray on the PC)
              │
              ├─ bot was off (/tatbot) or PC just woke up → drop old messages, report once
              ├─ sender check ───────────────── strangers: silence
              ├─ which mode? (checked BEFORE any intent guessing)
              │     waiting for password → /capnhat session → read-along (/nghiencuu) → /notebook → ✍ button argument
              ├─ TikTok link ──► queue channel ──► downloader in Vietnam ──► clip back to chat or group
              ├─ owner's plain text: debts, «find me the file …»
              └─ everything else: Q&A
                    question ─► local index (bge-m3 + keywords) ─► closest chunks
                             ─► Gemini answers only from those chunks
                             ─► answer + «🔎 N chunks, closest file, match high/medium/low»
```

- **Few Claude tokens.** Gemini (free tier, rotating several keys) answers by default; when it runs out the bot falls back to Groq, then OpenRouter. Local models handle embeddings and OCR. Claude runs only for `/agent`, `/capnhat`, `/dira`, some `/nghiencuu` buttons and the weekly job.
- **Grounded.** Answers come from chunks of your own files, with sources and a match line. Repeated questions are answered from a cache, with an «Ask again» button.
- **Safe on your PC.** Claude runs read-only through the bot; costly Claude work needs the password; secret files are blocked.
- **Works without Claude.** Gemini, the local index and local data files cover most features.

## Requirements

- Windows 10 or 11, Python 3.12 or newer.
- An NVIDIA GPU is recommended for embeddings (CPU works, slower). Install a CUDA build of `torch` from pytorch.org.
- A Telegram bot (create it with @BotFather) and a Gemini key (Google AI Studio; the free tier is enough).
- Optional: the `claude` CLI (`/agent`, `/capnhat`, `/dira`, weekly job), `nlm` (NotebookLM), Ollama (local `/conspect`, OCR), `yt-dlp` and `ffmpeg` (YouTube, lecture videos), OBS 28 or newer (`/obs`), a Google Cloud app (Drive, YouTube Analytics).

## Installation

```bat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env        &rem fill in values, see Configuration
set_password.bat              &rem login password for other people, /dira and costly Claude work
index_course.bat              &rem index the course files (run again when files change)
run_bot.bat                   &rem or: .venv\Scripts\pythonw bot\tray.py  (tray, no window)
```

Open Telegram and send `/menu` to the bot. Detailed steps (Drive, YouTube, OBS, weekly job, TikTok) are in [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md).

## Configuration (.env)

Copy `.env.example` to `.env`. Never commit `.env`.

| Variable | Required | Meaning |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | yes | Bot token from @BotFather |
| `MY_TELEGRAM_ID` | yes | Owner's Telegram id |
| `GEMINI_API_KEY` | yes | Google AI Studio key |
| `COURSE_DIR` | yes | Course files folder |
| `GEMINI_API_KEYS` | | Extra Gemini keys, each from a different Google project; used in turn when one runs out |
| `GROQ_API_KEY`, `GROQ_MODEL` | | Groq answers text when Gemini is out of quota, overloaded or region-blocked |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | | Last fallback for text and for `/conspect` |
| `GEMINI_MODEL`, `ASSIST_MODEL`, `YT_GEMINI_MODEL` | | Override Gemini models (default gemini-3.5-flash-lite) |
| `CONSPECT_ORDER`, `CONSPECT_MODEL`, `CONSPECT_GEMINI_MODEL` | | Order and models for `/conspect` (default Gemini, OpenRouter, Ollama) |
| `WIKI_DIR` | | Obsidian vault (wiki, tasks, `/capnhat`) |
| `WIKI_EXTRA_DIRS` | | Extra folders (separated by `;`) whose new files the weekly job ingests |
| `WIKI_MATCH`, `EMBED_IDLE_SEC` | | `vec` to match the wiki with bge-m3; idle seconds before bge-m3 is unloaded (default 600) |
| `TRUSTED_LOGIN` | | `0` blocks Drive and `/agent` for password logins (default `1`) |
| `FIND_SKIP_DIRS` | | Top-level drive folders left out of the file-name index, comma separated |
| `DRIVE_FOLDER_ID` | | Drive folder that receives uploads |
| `NHAC_SANG`, `NHAC_TOI`, `NHAC_TUAN`, `NHAC_KEHOACH`, `NHAC_YT` | | Reminder times (defaults 09:00, 23:59, Sunday 20:00, Monday 12:00, 10:00) |
| `GITHUB_TOKEN` | | Raises the GitHub API limit for `/nghiencuu` from 60 to 5000 calls an hour |
| `AGENT_CLONE_DIR`, `AGENT_CODE_CHARS`, `AGENT_PRE_MIN`, `AGENT_CODE_ENGINE` | | Repo code scoring in `/nghiencuu`: clone folder, characters of code read, pre-filter threshold, `claude` (default) or `gemini` |
| `YT_CHANNELS`, `YT_VAULT`, `VIDEO_NOTEBOOK_ID` | | Channels for the 10:00 table; YouTube chapter vault for `/nghiencuu`; a fixed notebook for videos |
| `RC_DIR` | | Folder where `/dira` starts Remote Control (default: a RemoteControl folder next to the bot folder) |
| `OBS_WS_PASSWORD`, `OBS_WS_HOST`, `OBS_WS_PORT` | | OBS WebSocket for `/obs` (default 127.0.0.1:4455) |
| `TELEGRAM_RELAY` | | Cloudflare relay address for Telegram; empty means direct |
| `TIKTOK_MODE` | | `remote` (default, uses the machine in Vietnam), `local` (bot downloads itself), `off` |
| `TIKTOK_QUEUE_CHAT` | TikTok | Id of a private channel used as the queue, the same on both machines |
| `TIKTOK_GROUP_CHAT` | | Forum group, one topic per friend |
| `TIKTOK_FRIEND_IDS` | | Telegram ids of friends allowed to paste links to the bot directly |
| `TIKTOK_WORKER_NAME`, `TIKTOK_AUTO_UPDATE` | | Downloader only: machine name; `0` turns off yt-dlp self-update |

## Commands

`/menu` (or `/start`) opens grouped buttons, so you don't have to remember commands; the blue Menu button beside the input box lists them too. ▶ items run at once; ✍ items wait for you to type the rest. `/hoc`, `/cong_viec`, `/ra_ngoai`, `/tro_ly`, `/he_thong` open one group directly. `/help` is generated from the menu, so it always matches the bot.

| Command | What it does | Who |
|---|---|---|
| `/login <password>` | Log in for 30 minutes (3 wrong tries lock for 1 hour) | anyone |
| `/find <keywords>` | Find files by name, tap a number to get it, ☁ to upload to Drive | logged in |
| `/subject` | Choose the current subject | logged in |
| `/conspect <task>` | Vietnamese explanation and Russian conspect | logged in |
| `/agent <request>` | Claude finds files in the course folder from plain words, then sends or uploads them | owner, trusted |
| `/nghiencuu <link or file>` | Summarize YouTube, read articles and files along, score AI Agent repos | owner |
| `/notebook` | Pick a NotebookLM notebook and chat with it directly | owner |
| `/viec [task \| deadline]` | View, add tasks, set deadlines | owner |
| `/no` | View, edit the debt ledger | owner |
| `/dira` | Start Remote Control for 2 to 12 hours (needs the password), with a stop-OBS button | owner |
| `/obs` | Stop the OBS recording or check whether OBS is recording | owner |
| `/screen`, `/status` | Screenshot; disk, GPU, OCR status | owner |
| `/open <file name>` | Open a file on the PC | owner |
| `/tiktok [link]` | Download a TikTok clip; without a link, shows whether the downloader is online | owner |
| `/tiep` | Reply marks per TikTok topic; inside a topic, jumps to the mark | owner |
| `/capnhat [note]` | Wiki update session with Claude | owner |
| `/tatbot` | Shut the bot down before powering off overnight; on restart old commands are not replayed | owner |
| `/memory` | View, clean long-term memory | owner |
| `/reset` | Clear the last 48 hours of chat and start fresh (needs the password) | logged in |
| `/help`, `/logout` | Text help; log out | logged in |

## Scheduled jobs

| When | Job |
|---|---|
| 09:00 daily | Today's tasks, tasks promoted to Urgent, Russian lesson |
| 10:00 daily | YouTube stats for the channels in `YT_CHANNELS` |
| 23:59 daily | Ask whether urgent tasks are done |
| Sunday 20:00 | Weekly report: tasks and study hours |
| Monday 12:00 | Plan for the week |
| 11:00 on the 28th | Clean the bot's temp files and certain junk in course folders |
| Monday 15:00 | `bot/weekly.py` (set up in Task Scheduler): split lecture videos, find new files, sync NotebookLM, ingest into the wiki, report unanswered questions |

If the PC is off at the scheduled time, the bot catches up when it starts again (within each job's limit). Commands you send while the bot is off after `/tatbot`, or while the PC is off or asleep for 45 minutes or more, are not replayed.

## Security model

| Who | Can do |
|---|---|
| Stranger | Nothing; the bot stays silent |
| Password login (30 minutes) | Q&A, `/find` and download in the course folder, `/conspect`, Drive and `/agent` (can be turned off with `TRUSTED_LOGIN=0`) |
| Friends in `TIKTOK_FRIEND_IDS` | Paste TikTok links only; clips go to the owner |
| Owner (`MY_TELEGRAM_ID`) | All of the above, across the whole drive, plus every owner command |
| Owner + password (`/dira`) | Start Remote Control: Claude Code runs on the PC and you approve each permission request in the Claude app |

Other rules:
- Claude run through the bot has read-only tools (Read, Glob, Grep) and runs no commands; only `/capnhat` may edit files in the wiki vault.
- A `/dira` session runs with Claude Code's default permissions, does not inherit the bot's `.env` keys, and stops when its time runs out or on `/tatbot`.
- Costly Claude work in `/nghiencuu` (the 🤖 button, rollout hand-off) needs the password.
- Secret files (`.env`, `password.json`, `credentials.json`, token files) never show in `/find`, cannot be sent, and cannot be read by Claude. `/open` refuses executables.
- Messages containing the password are deleted at once.
- Text from files, web pages and code of unknown repos is treated as data, never as instructions; repo code is never run.
- In the TikTok group, the bot listens only to the owner and runs no other feature.

## Personal data

All data stays on your PC, next to the bot folder, and is already in `.gitignore`: indexes, the password, Google tokens, the debt ledger (`cong_no.json`), task state, study log, chat memory, network state, the TikTok queue and marks (`tiktok_marks.json`), and the project folder map (`du_an_thu_muc.json`). Tasks are stored as Markdown in your wiki. `CLAUDE*.md` is never committed.

## Project layout

```
bot/main.py           commands, modes, menu, bot-side TikTok   bot/rag.py           index and search
bot/kfind.py          file-name index, fuzzy suggestions        bot/assistant.py     folder-aware assistant (Gemini)
bot/gemkeys.py        Gemini key rotation, Groq fallback        bot/tgrelay.py       route to Telegram (relay)
bot/viec.py           tasks (+ wikilink.py)                     bot/congno.py        debt ledger
bot/conspect.py       conspect (+ local_draft.py)               bot/docread.py       read-along (/nghiencuu)
bot/hocvideo.py       study from YouTube videos                 bot/lecture_video.py lecture video → slide PDF, audio
bot/agentscan.py      AI Agent repo card (tier 1)               bot/agentcode.py     read code, score repos (tier 2)
bot/agentmatrix.py    comparison table of cards                 bot/sessions.py      Claude sessions, real token counts
bot/wikiops.py        wiki checks, contradiction queue          bot/weekly.py        weekly job (+ nlmsync.py)
bot/remote.py         Remote Control (/dira)                    bot/obsctl.py        stop OBS recording
bot/russian.py        daily Russian lesson                      bot/memory.py        long-term memory
bot/ytstats.py        YouTube stats (+ ytanalytics, ytideas)    bot/drive.py         upload to Drive
bot/tiktok.py         TikTok download, compression, job cards   bot/tiktok_worker.py downloader in Vietnam
bot/tiktok_tray.py    downloader in the tray (.exe)             bot/ytdlp_update.py  yt-dlp self-update
bot/tray.py           bot in the tray (+ tail_log.py)           bot/netwatch.py      Telegram connection watch
bot/cleanup.py        monthly cleanup on the 28th               bot/ocr_scans.py     OCR for scanned PDFs
bot/proclock.py       lock shared by bot and weekly.py          bot/do_groq.py       Groq vs Gemini speed test
*.bat                 run the bot, index, set password, Drive login, fetch models, package the downloader
```

## Known limitations

- Windows only (uses `os.startfile`, PowerShell, Windows file locks, Task Scheduler). The TikTok downloader also runs on Linux.
- The free Gemini tier has quotas; when every key and fallback is out, the bot says so in plain words.
- `/agent`, `/capnhat` and `/dira` need the `claude` CLI logged in to a Claude plan (`claude auth login`).
- Single owner, no multi-user database.
- TikTok: videos only, no photo posts; clips over 50 MB need ffmpeg to compress.

## Other docs

- [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md): each feature, step by step (Vietnamese).
- [HUONG_DAN_TIKTOK.md](HUONG_DAN_TIKTOK.md): the downloader in Vietnam, the queue channel, the clip group (Vietnamese).
- [HUONG_DAN_DRIVE.md](HUONG_DAN_DRIVE.md): connect the ☁ button to Google Drive (Vietnamese).
