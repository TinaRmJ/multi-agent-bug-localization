# === Cell 26 (v2): use NON-Gemini models through the same call_model (setup + availability test, ~free) ===
# Needs Cell 1 and Cell 4. Run this once per Colab session BEFORE Cells 25, 27, 28, 29.
# Vertex AI also serves open-weight models of other companies ("MaaS"), paid from the same Google Cloud credit,
# e.g. OpenAI's gpt-oss-120b (about USD 0.09 / 0.36 per 1M input / output tokens - ~15-25x cheaper than Gemini Flash).
# After this cell, call_model() sends a prompt to whatever MODEL currently names:
#   MODEL = 'gemini-3.5-flash'            -> Gemini, exactly as before (Cell 4's function)
#   MODEL = 'openai/gpt-oss-120b-maas'    -> OpenAI-compatible Vertex endpoint, same temperature, JSON output
# The cell then tests which other models answer, and prints a list to send to Claude.
import subprocess, sys, time, random, json, re
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'openai'], check=True)
import openai
import google.auth
import google.auth.transport.requests

assert 'call_model' in globals(), 'Run Cell 4 first (Gemini client)'
GEMINI_MODEL = 'gemini-3.5-flash'
if 'call_model_gemini' not in globals():
    call_model_gemini = call_model                 # keep Cell 4's Gemini function
MODEL = GEMINI_MODEL

CANDIDATES = [                                     # other model families on Vertex AI (open-weight MaaS)
    'openai/gpt-oss-120b-maas',
    # DeepSeek
    'deepseek-ai/deepseek-v3.2-maas', 'deepseek-ai/deepseek-v3.1-maas', 'deepseek-ai/deepseek-r1-0528-maas',
    # Alibaba Qwen
    'qwen/qwen3-235b-a22b-instruct-2507-maas', 'qwen/qwen3-next-80b-a3b-instruct-maas',
    'qwen/qwen3-coder-480b-a35b-instruct-maas',
    # Meta Llama
    'meta/llama-4-maverick-17b-128e-instruct-maas', 'meta/llama-4-scout-17b-16e-instruct-maas',
    'meta/llama-3.3-70b-instruct-maas',
]
LOCATIONS = ['global', 'us-central1', 'us-east5', 'us-south1']
MAAS_LOCATION = {}                                 # model -> location that worked
JSON_MODE = {}                                     # JSON mode OFF by default: gpt-oss returned broken text with it;
                                                   # the prompts already ask for JSON and parse_json is tolerant

_creds, _ = google.auth.default(scopes=['https://www.googleapis.com/auth/cloud-platform'])


def _client(location):
    if not _creds.valid:
        _creds.refresh(google.auth.transport.requests.Request())
    host = 'aiplatform.googleapis.com' if location == 'global' else f'{location}-aiplatform.googleapis.com'
    return openai.OpenAI(base_url=f'https://{host}/v1/projects/{PROJECT_ID}/locations/{location}/endpoints/openapi',
                         api_key=_creds.token, timeout=240)   # a hanging request fails after 4 min and is retried


def _maas_once(model, prompt, location):
    kwargs = dict(model=model, messages=[{'role': 'user', 'content': prompt}], temperature=TEMPERATURE,
                  max_tokens=32768)                # room for reasoning + answer (avoids cut-off JSON)
    if JSON_MODE.get(model, False):
        try:
            return _client(location).chat.completions.create(response_format={'type': 'json_object'}, **kwargs)
        except openai.BadRequestError as e:
            if 'response_format' not in str(e) and 'json' not in str(e).lower():
                raise
            JSON_MODE[model] = False                 # model does not support JSON mode: ask without it
    return _client(location).chat.completions.create(**kwargs)


def call_model_maas(prompt, max_tries=7):
    """Same contract as Cell 4's call_model: returns (text, usage dict); retries on rate limits / server errors."""
    wait = 30
    location = MAAS_LOCATION.get(MODEL, 'global')
    for attempt in range(1, max_tries + 1):
        try:
            t0 = time.time()
            resp = _maas_once(MODEL, prompt, location)
            u = resp.usage
            details = getattr(u, 'completion_tokens_details', None)
            usage = {'input_tokens': getattr(u, 'prompt_tokens', 0) or 0,
                     'output_tokens': getattr(u, 'completion_tokens', 0) or 0,
                     'thinking_tokens': 0,               # reasoning tokens are included in output_tokens here
                     'reasoning_tokens_in_output': (getattr(details, 'reasoning_tokens', 0) or 0) if details else 0,
                     'latency_s': round(time.time() - t0, 2), 'attempts': attempt, 'model': MODEL}
            text = resp.choices[0].message.content or ''
            if not re.search(r'\{.*\}', text, re.S) and attempt < max_tries:
                # gpt-oss sometimes returns an empty or cut-off answer without any JSON object: ask again
                print(f'  answer without JSON, retry {attempt}')
                continue
            return text, usage
        except (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError,
                openai.InternalServerError) as e:
            if attempt == max_tries:
                raise
            sleep = wait + random.uniform(0, 10)
            print(f'  API error ({str(e)[:80]}...), retry {attempt} in {sleep:.0f}s')
            time.sleep(sleep)
            wait = min(wait * 2, 600)


def call_model(prompt, max_tries=7):
    if MODEL.endswith('-maas'):
        return call_model_maas(prompt, max_tries)
    return call_model_gemini(prompt, max_tries)


# ---- which other models answer? (tiny test calls, a fraction of a cent). One model per company is enough.
AVAILABLE = []
for m in CANDIDATES:
    company = m.split('/')[0]
    if any(a.split('/')[0] == company for a in AVAILABLE):
        continue                                   # this company already has a working model
    errors = []
    for loc in LOCATIONS:
        try:
            MODEL = m
            MAAS_LOCATION[m] = loc
            text, usage = call_model_maas('Reply only with this JSON and nothing else: {"ok": true}', max_tries=1)
            parsed = parse_json(text)
            print(f'OK   {m} @ {loc}: {text.strip()[:60]!r} -> parsed {parsed}')
            AVAILABLE.append(m)
            break
        except Exception as e:
            errors.append(f'{loc}: {type(e).__name__} {str(e)[:110]}')
    else:
        MAAS_LOCATION.pop(m, None)
        print(f'NO   {m}\n       ' + '\n       '.join(errors))
MODEL = GEMINI_MODEL
print('\nAVAILABLE =', AVAILABLE)
print('MAAS_LOCATION =', MAAS_LOCATION)
print('MODEL is back to', MODEL)
