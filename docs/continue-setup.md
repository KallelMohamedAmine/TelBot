# TelBot — VS Code coding assistant (Continue)

Simple guide for **everyone**: supervisors, station operators, and developers.

---

## Two products, one Ollama

TelBot has two ways to use AI. Both stay private (no public ChatGPT).


| Product                      | Who uses it           | Where                                      | Needs Docker?          |
| ---------------------------- | --------------------- | ------------------------------------------ | ---------------------- |
| **Document chat** (web)      | Anyone with a browser | [http://station:8080](http://station:8080) | Yes (`docker compose`) |
| **Code assistant** (VS Code) | Developers            | Continue extension                         | **No**                 |


```text
Document chat:   Browser  →  TelBot Docker stack  →  Ollama
Code assistant:  VS Code  →  Continue             →  Ollama   (often on the station)
```

---

## Who does what (read this first)

### A. Company station (once)

Someone with access to the RTX 4080 machine:

1. Install / keep **Ollama** running.
2. Download the heavy coding model **once**:
  ```bash
   ollama pull deepseek-coder-v2:16b
   ollama pull qwen2.5-coder:3b
  ```
3. Let other PCs on the **company LAN** reach Ollama (port `11434`).
  Example (then restart Ollama):
4. Note the station’s IP address (example: `192.168.1.50`).
5. Firewall: allow `11434` **only** from the internal network — never the public internet.

### B. Each developer laptop (every developer)

1. Install **VS Code**.
2. Install the **Continue** extension (VS Code Marketplace).
3. Copy the sample config from this repo:
  - File in repo: `[continue/config.yaml](../continue/config.yaml)`
  - Paste it here on Windows: `%USERPROFILE%\.continue\config.yaml`
  - Or on Linux/macOS: `~/.continue/config.yaml`
4. **Change the address** so Continue uses the station (not the laptop):
  Find every line like:
   Replace with the station IP:
   (Use your real station IP.)
5. Save the file. Open Continue in VS Code → choose **DeepSeek Coder v2 16B (station)**.

**You do not run** `ollama pull deepseek-coder-v2:16b` on the laptop.

---

## Quick picture

```text
┌─────────────────────┐         company LAN          ┌──────────────────────────┐
│  Developer laptop   │  ─────────────────────────►  │  Company station         │
│  VS Code + Continue │   http://STATION_IP:11434    │  Ollama                  │
│  (no DeepSeek file) │                              │  deepseek-coder-v2:16b   │
└─────────────────────┘                              └──────────────────────────┘
```


| Machine | Installs           | Downloads the ~9 GB DeepSeek model? |
| ------- | ------------------ | ----------------------------------- |
| Station | Ollama             | **Yes** (once)                      |
| Laptop  | VS Code + Continue | **No**                              |


---

## Sample config explained (simple)

File: `[continue/config.yaml](../continue/config.yaml)`


| Setting                          | Meaning                                                                                          |
| -------------------------------- | ------------------------------------------------------------------------------------------------ |
| `provider: ollama`               | Use local/company Ollama — not OpenAI / cloud                                                    |
| `model: deepseek-coder-v2:16b`   | Name of the coding model on the station                                                          |
| `apiBase`                        | **Where** Ollama is — station IP for shared use, or `127.0.0.1` only if Ollama is on the same PC |
| `roles: chat / edit / apply`     | Ask questions, change code, apply changes                                                        |
| `roles: autocomplete`            | Small model for Tab suggestions while typing                                                     |
| `allowAnonymousTelemetry: false` | **Required** — do not send usage data outside                                                    |


---

## How to use Continue day to day


| I want to…           | Do this                                                         |
| -------------------- | --------------------------------------------------------------- |
| Ask about code       | Open the Continue sidebar → pick DeepSeek → type your question  |
| Change selected code | Select code → ask Continue to refactor / fix → apply the result |
| Autocomplete         | Just type; press Tab if a suggestion appears                    |
| Switch model         | Use the model picker at the bottom of the Continue panel        |


---

## Optional: small model on the laptop

If the network is down, a developer may pull a **small** model only:

```bash
ollama pull qwen2.5-coder:3b
```

Point **only that** model’s `apiBase` to `http://127.0.0.1:11434`.  
Keep DeepSeek’s `apiBase` on the **station** when the LAN is available.

---

## Privacy rules (must follow)

- [ ] `allowAnonymousTelemetry: false` in the config
- [ ] No OpenAI, Anthropic, or other cloud providers in the config
- [ ] `apiBase` is the station LAN address or `127.0.0.1` — never a public URL
- [ ] Station port `11434` is blocked from the internet

---

## If something fails


| Problem                         | What to check                                                                                           |
| ------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Continue cannot reach the model | Station Ollama running? Correct `STATION_IP`? Firewall allows `11434`?                                  |
| Model name missing              | On the station: `ollama list` — is `deepseek-coder-v2:16b` there?                                       |
| Very slow / out of memory       | On station set `OLLAMA_MAX_LOADED_MODELS=1`. Do not run huge TelBot chat and DeepSeek at the same time. |
| Still using localhost           | Laptop config still says `127.0.0.1` — change to station IP                                             |


Test from a laptop:

```bash
curl http://STATION_IP:11434/api/tags
```

You should see the station’s models listed (including DeepSeek).

---

## Other TelBot docs


| Doc                            | What it covers                                 |
| ------------------------------ | ---------------------------------------------- |
| [README](../README.md)         | Whole project + short code-generation section  |
| [deployment.md](deployment.md) | How to deploy the **web** chatbot with Docker  |
| This file                      | How to set up the **VS Code** coding assistant |


Docker Compose does **not** install Continue. Continue is installed on each developer PC and pointed at the station’s Ollama.