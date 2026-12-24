<div align="center">

<img src="TrialChatbotVoice/static/Disha.webp" alt="Disha, the IIIT Nagpur chatbot" width="150">

# Disha

**Ask anything about IIIT Nagpur by typing or speaking, in English, Hindi or Hinglish.**

![Python 3.12+](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white) ![Google Gemini](https://img.shields.io/badge/Gemini-6A0DAD?style=for-the-badge&logo=googlegemini&logoColor=white) [![MIT License](https://img.shields.io/badge/License-MIT-2EA44F?style=for-the-badge)](LICENSE)

[Install](#install) · [How it works](#how-it-works) · [Common tasks](#common-tasks) · [Troubleshooting](#troubleshooting)

</div>

---

| | What Disha can do |
|:---:|:---|
| 💬 | **Ask in your language.** English, Hindi and Hinglish all work. |
| 🎙️ | **Speak instead of typing.** Speech is turned into text on your own computer. |
| 🔁 | **Ask follow-ups.** "What is their email?" works, because Disha remembers the conversation. |
| 📚 | **See the sources.** Answers list the knowledge base entries they came from. |
| 🤷 | **No bluffing.** Disha is told to say so when it doesn't know. |

**Try asking:** "Who is the registrar?" · "What are the hostel fees?" · "रजिस्ट्रार कौन हैं?"

> [!NOTE]
> Disha's information dates from 2023 to 2025. Check fees, dates and contacts on [iiitn.ac.in](https://iiitn.ac.in) before relying on them.

## Install

### 1. Get these ready

- [Python 3.12 or newer](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads)
- A [Gemini API key](https://aistudio.google.com/apikey)
- A [Pinecone API key](https://app.pinecone.io)

### 2. Download and install

**macOS or Linux**

```bash
git clone https://github.com/LaKsHiT013/DishaChatBot.git
cd DishaChatBot
python3 -m venv .venv
source .venv/bin/activate
pip install -r RAG/requirements.txt
cp .env.example .env
```

<details>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
git clone https://github.com/LaKsHiT013/DishaChatBot.git
cd DishaChatBot
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r RAG/requirements.txt
copy .env.example .env
```

</details>

### 3. Add your keys

Open the new `.env` file in any text editor and paste each key after its `=`:

```ini
GOOGLE_API_KEY=your-gemini-key
PINECONE_API_KEY=your-pinecone-key
```

> [!IMPORTANT]
> Keep `.env` private. Git already ignores it, so it won't be committed.

### 4. Load the knowledge base

You only need to do this once, and again whenever the information changes.

```bash
python RAG/rag_input.py
```

### 5. Start Disha

```bash
streamlit run RAG/app.py
```

Disha opens in your browser at **http://localhost:8501**. 🎉

To use the small chat widget instead, run `python TrialChatbotVoice/app.py` and open http://127.0.0.1:5001.

**Coming back later?** Open a terminal in the `DishaChatBot` folder, activate the environment again (`source .venv/bin/activate`, or `.venv\Scripts\Activate.ps1` on Windows), then repeat step 5.

## How it works

```mermaid
flowchart LR
    V["🎙️ Voice"] -->|Whisper| Q["Question"]
    T["⌨️ Text"] --> Q
    Q --> R["Fill in details<br/>from the chat"]
    R --> P[("Pinecone<br/>207 entries")]
    P -->|5 closest entries| G["Gemini"]
    G --> A["💬 Answer<br/>+ sources"]
```

Disha looks up the most relevant entries first, then Gemini writes an answer from them. This is called retrieval-augmented generation (RAG). Its behaviour is set in [the system prompt](RAG/system_prompt.txt).

## Common tasks

| I want to… | Do this |
|---|---|
| Update the information | Edit `RAG/iiitn.csv`, then run `python RAG/rag_input.py`. Only changes are uploaded. |
| See what a question finds | `python RAG/rag_retrieve.py "HoD of CSE"` |
| Measure answer quality | `python Evaluation/evaluate.py` ([how scoring works](Evaluation/README.md)) |
| Run the tests | `pip install -r requirements-dev.txt`, then `pytest`. No keys needed. |

<details>
<summary><b>Optional settings for <code>.env</code></b></summary>

| Setting | Default | What it changes |
|---|---|---|
| `DISHA_CHAT_MODEL` | `gemini-3.8-flash` | The Gemini model that writes answers |
| `PINECONE_INDEX` | `iiitn-disha-v2` | The Pinecone index that holds the knowledge base |
| `WHISPER_MODEL` | `small` | The speech model. `tiny` is faster but poor at Hindi. |

</details>

## Troubleshooting

| Problem | Fix |
|---|---|
| `GOOGLE_API_KEY is not set` or `PINECONE_API_KEY is not set` | Do [step 3](#3-add-your-keys) and make sure the file is named exactly `.env`. |
| `Pinecone index 'iiitn-disha-v2' not found` | Do [step 4](#4-load-the-knowledge-base). |
| "Something went wrong" in the chat | The terminal running Disha shows the actual error. |
| The first voice question is very slow | Disha is downloading the speech model (about 0.5 GB). This happens once. |
| `streamlit: command not found` | Activate the environment again: `source .venv/bin/activate`. |
| Windows says running scripts is disabled | Use Command Prompt instead, and activate with `.venv\Scripts\activate.bat`. |

## What's in the repo

| Folder | Contents |
|---|---|
| `RAG/` | The chatbot, its knowledge base and the Streamlit app |
| `TrialChatbotVoice/` | The chat widget (Flask), using the same chatbot |
| `Evaluation/` | Test questions and scoring |
| `tests/` | Automated tests |
| `Data/` | Source JSON files and a CSV merging tool |
| `models/`, `LLM/` | Fine-tuning experiments with Llama 3.2 and Phi-3.5. The chatbot does not use these. |
| `experiments/` | Early voice recording trials. The chatbot does not use these. |

## Contributors

Made by **Lakshit Upreti** and **Gyanbardhan**.

## License

[MIT](LICENSE)
