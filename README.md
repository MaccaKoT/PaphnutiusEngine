# PaphnutiusEngine (working title: AI Companion Demo)

> **Status: early prototype / in development.** The Unreal Engine project has **not been created yet**.
> What exists today is the design and a working, tested Python prototype of the companion's "brain" (Layer 2).
> This is a personal, non-commercial project.

A 5–10 minute Unreal Engine 5 demo about a weekend walk. You play an office worker; next to you walks your girlfriend, a final-year university student. The twist: **she perceives the world herself** (objects, events, how *you* behave) and comments on it out loud, with an AI-generated voice, when it makes sense. She is not a chat NPC: you never type to her, she speaks rarely, and she is allowed to stay silent. Gameplay is secondary, the companion is the point.

**Mission:** show how good AI-driven games can feel, and that AI is the next step that opens new possibilities, not something to fight.

## What she might say

| Situation | Line |
|---|---|
| A bridge that looks fragile | "This bridge looks fragile. Want me to go first?" |
| An abandoned house nearby | "I think that house is abandoned. Come over here!" |
| The wind picks up | "The wind is getting stronger. It's so fresh." |
| The player stands at a cliff edge for a long time | quietly: "Hey, is everything alright?" |
| The player walks past everything without stopping | teasing: "We're on a walk, not at work, you know." |

The last two are the core idea: she reacts not only to *objects* but to *how the player plays*.

## Architecture: four layers

```mermaid
flowchart LR
    subgraph L1["Layer 1: Perception (UE Blueprints)"]
        A["BP_Commentable + GameplayTags on objects"] --> B["Vision cone + LOS traces"]
        B --> C["Reason scoring"]
        C --> D(("World event bus"))
        P["Player behaviour: idle at edge, rushing past POIs"] --> D
        W["Ambient: wind, weather"] --> D
    end
    subgraph L2["Layer 2: Brain (prototype in /brain)"]
        D --> E["Rule trigger + scoring"]
        E --> F["Anti-annoyance limiter"]
        F --> G["Prompt builder + last 5 events"]
        G --> H["LLM: Grok API, or local Qwen GGUF"]
        H --> I["Strict JSON validation + whitelists"]
        I -. "API failure / invalid output" .-> J["Fallback phrase bank"]
    end
    subgraph L3["Layer 3: Voice and face"]
        K["Runtime TTS: Piper / Kokoro, sentence by sentence"] --> M["MetaHuman lip sync"]
    end
    subgraph L4["Layer 4: Body"]
        N["AIController follow + NavMesh"] --> O["AnimBP: additive gestures + look-at"]
    end
    I -->|"{text, emotion, gesture, look_at}"| K
    J --> K
    I --> N
```

1. **Perception.** Objects carry `BP_Commentable` and GameplayTags (invisible to the player). The companion's vision cone and line-of-sight traces decide what she "sees"; candidate reasons to speak are scored and published to a world event bus, together with player-behaviour and ambient events.
2. **Brain.** A cheap rule layer decides *whether* to wake the LLM at all. The LLM gets a short prompt (event, reason, last 5 events) and must answer with strict JSON `{text, emotion, gesture, look_at}`. The answer is validated against whitelists; if the API fails or the output is invalid, a canned phrase is used. Primary plan: a local Qwen GGUF model; optional cloud models (Grok, DeepSeek) with the player's own key (BYOK).
3. **Voice and face.** Georgy Dev plugins (Runtime TTS with Piper/Kokoro, MetaHuman Lip Sync), speech generated sentence by sentence to keep latency low.
4. **Body.** AIController follows the player on a NavMesh; an animation blueprint plays additive gestures and look-at driven by the JSON fields.

## Anti-annoyance rules

She must feel like a person on a walk, not a notification system. Implemented in the prototype (`brain/companion_brain/limiter.py`):

- **Silence is a valid answer**: most events never reach the LLM, and the model itself may return an empty `text`.
- **Minimum gap** between any two phrases (8 s by default).
- **Phrases-per-minute limit** (3 by default).
- **Cooldown per category** (poi / behaviour / ambient) and **per subject** (she won't comment on the same bridge twice in two minutes).
- **Memory of the last 5 events** (and what she said about them) goes into every prompt so she doesn't repeat herself.

## Built with Grok

The Layer 2 brain prototype in [`/brain`](brain/) talks to the **xAI API** (OpenAI-compatible, `https://api.x.ai/v1`, key from `XAI_API_KEY`, model `grok-4.7` by default, configurable). Grok is asked for structured JSON (json_schema response format), and the reply is validated again on our side before anything reaches the game. Grok is also used as a second opinion on the architecture of this project.

Honest status: the Grok client is implemented and unit-tested against a faked HTTP layer. It has not yet been run against the live API in this repo, and no real Grok outputs are included here. Everything under `brain/examples/` is clearly labelled **mock** output (a fixed offline table, not a model).

Run it yourself:

```bash
cd brain
python -m venv .venv && source .venv/bin/activate   # optional
pip install -r requirements.txt                     # only pytest, for the tests

python -m pytest -q                                 # unit tests
python -m companion_brain scenarios/cliff_edge.json --mock        # offline, no key needed
python -m companion_brain scenarios/walk_mix.json --mock --lang ru

export XAI_API_KEY=...                              # real Grok run
python -m companion_brain scenarios/walk_mix.json
# optional: XAI_MODEL=grok-4.20-0309-non-reasoning for lower latency
```

See [`brain/README.md`](brain/README.md) for details.

## Roadmap

| Stage | Goal | Status |
|---|---|---|
| E0 | Setup: Unreal Engine 5.8, Cursor, API keys, plugins | In progress: UE 5.8 and Cursor installed; plugins not purchased yet |
| E1 | Biggest risk: LLM → TTS → lip-sync chain, voice latency ≤ 3 s | Not started (LLM stage prototyped in Python only) |
| E2 | Prompt and JSON contract | Early prototype in `/brain` (Python, outside Unreal) |
| E3 | Body and animation: follow, gestures, look-at | Not started |
| E4 | Greybox level with 10–15 points of interest, perception | Not started |
| E5 | End-to-end run and a demo video | Not started |
| E6 | Documentation | Not started |

Target: a playable demo within a few weeks, not a commercial release.

## Tech plan

- Unreal Engine 5.8, Blueprints first. Game logic is assembled by hand; C++ modules (HTTP, audio, TTS) are written with an AI coding agent in Cursor.
- Voice/face plugins by Georgy Dev (Audio Importer, Runtime TTS, MetaHuman Lip Sync, Chatbot Integrator).
- Open question: Kokoro has no Russian voice as far as I know, so Piper is the realistic option for Russian speech.

## Русское резюме

**PaphnutiusEngine**: личное некоммерческое демо на Unreal Engine 5 (5–10 минут): прогулка в выходной, рядом с героем идёт подруга-студентка, которая сама замечает мир и к месту комментирует его голосом, сгенерированным ИИ. Она говорит редко и может промолчать. Проект на ранней стадии: проекта в Unreal ещё нет, готов рабочий прототип «мозга» (слой 2) на Python с Grok API, моком без ключа и тестами.

## Author

Sergey Andreev, game developer: [andreev.world](https://andreev.world) · [X @aaandreev_s](https://x.com/aaandreev_s) · [Telegram](https://t.me/andreevdev) · games on Steam: see the [profile](https://github.com/MaccaKoT)

## License

[MIT](LICENSE)
