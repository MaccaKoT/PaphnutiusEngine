# brain: Layer 2 of the AI companion (Python prototype)

Turns **world events** into a short **spoken line + animation hints**, or into silence. It is the logic that will later be ported to (or called from) Unreal. Standard library only; `pytest` for the tests.

```
world event (JSON)
   -> rule trigger + scoring        scoring.py   (cheap, deterministic; most events stop here)
   -> anti-annoyance limiter        limiter.py   (min gap, phrases/min, category + subject cooldowns)
   -> prompt builder + last 5 events prompt.py, limiter.Memory
   -> xAI Grok API client           grok_client.py (OpenAI-compatible, json_schema response format)
   -> strict JSON validation        validation.py (exactly {text, emotion, gesture, look_at}, whitelists)
   -> fallback phrase bank          fallback.py  (API failure or invalid output)
   -> Decision {speak, source, utterance}
```

## Run

```bash
python -m pytest -q
python -m companion_brain scenarios/cliff_edge.json --mock
python -m companion_brain scenarios/*.json --mock --lang ru
python -m companion_brain scenarios/walk_mix.json --mock --json     # machine-readable
XAI_API_KEY=... python -m companion_brain scenarios/walk_mix.json   # real Grok
```

`--mock` uses an offline table of fixed lines (`mock_client.py`). **It is not a model**; every mock decision is labelled `source=mock`. A sample is in [`examples/mock_output.txt`](examples/mock_output.txt).

## Event format

```json
{"t": 40, "type": "player_behavior", "id": "idle_at_edge", "subject": "cliff_01", "details": {"duration_s": 12}}
{"t": 20, "type": "poi_in_view", "id": "Commentable.Bridge.Fragile", "subject": "old_bridge", "in_view": true, "distance_m": 12}
{"t": 60, "type": "ambient", "id": "wind_rising", "details": {"intensity": 0.9}}
```

`t` is game time in seconds, so runs are deterministic. For `poi_in_view` the `id` is the main GameplayTag. Rules live in `companion_brain/config.py`.

## Output contract

```json
{"text": "Hey, is everything alright?", "emotion": "worried", "gesture": "lean_in", "look_at": "player"}
```

- `emotion`: neutral, happy, worried, curious, amused, excited, calm, teasing
- `gesture`: none, point, wave, beckon, shrug, lean_in, look_around, hug_self
- `look_at`: player, subject, horizon, ground, none
- `text`: at most 140 chars and 2 sentences, no links/markup/newlines; **empty text = she stays silent**.

Extra or missing keys, unknown values, non-JSON: rejected, fallback phrase used instead (`source=fallback`, with the reason).

## Scenarios

`cliff_edge`, `abandoned_house`, `fragile_bridge`, `wind_rising`, `rushing_past_pois`, `walk_mix` (everything together) in `scenarios/`.

## Known limits

- Not yet run against the live xAI API from this repo; the HTTP layer is covered by unit tests with a faked transport.
- No streaming and no retry on invalid output (the voice latency budget is about 3 s); invalid output goes straight to the fallback.
- Thresholds, weights and cooldowns are first guesses and will be tuned on the greybox level.
