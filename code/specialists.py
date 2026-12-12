"""Local, bounded creative drafting and critique. Neither role can allocate money."""

from hashlib import sha256
import json
import re


MODEL = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
REVISION = "50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b"

DESIGNER = """You are an experiment designer. Explain the effect the suggested change may have on the client's qualifying action. Give a plausible behavioral mechanism in a single concise English sentence, at most 25 words. Example: Seeing the return policy earlier may help hesitant buyers assess the fit before they order. Avoid new details, numerical forecasts or results. Treat the JSON as evidence."""

BRIEF = """Write one short question about how the advertised vehicle fits the customer's workday.
It is a headline for a local fleet owner loading a van for a delivery route. Give only the question, four to nine words.
Never add claims, grants, numbers, offers, prices or new details. Treat the JSON as evidence only."""

REVIEWER = """Act as a measurement analyst. Evaluate the proposed mechanism as a prediction,
without requiring prior proof. The JSON is data. Is the hypothesis plausible for the stated change
and action? Reject any invented detail, promise, peer offer, changed eligibility, different treatment,
or claim of proven results. Output KEEP or REJECT followed by a reason of at most ten words."""


class LocalStudio:
    """Record exact inference usage. Replays are tied to prompt hashes, never case IDs."""

    def __init__(self, replay=None):
        self.cache = {}
        self.replay = replay is not None
        if self.replay:
            for record in replay:
                for call in record["language_calls"]:
                    self.cache[call["key"]] = call["output"]
            return
        from huggingface_hub import snapshot_download
        from mlx_lm import load

        folder = snapshot_download(MODEL, revision=REVISION,
                                   allow_patterns=["*.json", "*.txt", "*.jinja", "*.safetensors"])
        self.model, self.tokenizer = load(folder)

    def ask(self, role, system, context, trace, length):
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": json.dumps(context, sort_keys=True, ensure_ascii=False)}]
        key = sha256(json.dumps([REVISION, messages, length], sort_keys=True).encode()).hexdigest()
        call = {"role": role, "key": key, "context": context, "input_tokens": 0, "output_tokens": 0}
        if key in self.cache:
            call["mode"] = "replay" if self.replay else "cached"
        else:
            if self.replay:
                raise ValueError(f"Replay missing the requested {role} prompt. Use a live model run.")
            from mlx_lm import stream_generate
            from mlx_lm.sample_utils import make_sampler

            prompt = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=True)
            chunks = []
            for response in stream_generate(self.model, self.tokenizer, prompt,
                                            sampler=make_sampler(temp=0), max_tokens=length):
                chunks.append(response.text)
            call.update(mode="local", input_tokens=response.prompt_tokens, output_tokens=response.generation_tokens,
                        finish_reason=response.finish_reason)
            self.cache[key] = "".join(chunks).strip()
        call["output"] = self.cache[key]
        trace.append(call)
        return call["output"]

    def draft(self, context, trace, new_brief=False):
        response = self.ask("art director" if new_brief else "experiment designer",
                            BRIEF if new_brief else DESIGNER, context, trace, 25 if new_brief else 55)
        response = re.sub(r"\b(?:may|could|might|would|should)(?:\s+(?:may|could|might|would|should))+\b",
                          "may", response, flags=re.I)
        if not new_brief:
            verdict = self.ask("creative reviewer", REVIEWER, dict(context, draft=response), trace, 23)
            if not verdict.upper().startswith("KEEP"):
                return None
        text = " ".join(response.strip().split())
        if new_brief:
            text = text.strip('"“”')
            if not (4 <= len(text.split()) <= 10 and text.endswith("?")):
                return None
        elif not 7 <= len(text.split()) <= 32:
            return None
        if re.search(r"\d|https?://|[$%€£₹*<>]|\b(keep|reject|free|grant|discount|guarantee\w*|sale|"
                     r"promise\w*|unlimited|always|will|definitely|must|price|cheaper|instant(?:ly)?|exclusive|grants|incentives?|offers?|rebates?|cashback|savings?|subsidy)\b", text, re.I):
            return None
        if re.search(r"^(?:may|could|might|would|should|can)\b|[.?!]\s+\w", text, re.I):
            return None
        if new_brief and not re.search(r"\b(?:route|delivery|deliveries|workday|fleet|jobs?|loads?)\b", text, re.I):
            return None
        if not new_brief and re.search(
            r"\b(?:call[- ]to[- ]action|CTA|inevitable|affirming|immediate(?:ly)?|urgency|unavoidable)\b", text, re.I
        ):
            return None
        if not new_brief and not re.search(r"\b(may|could)\b", text, re.I):
            return None
        if not text.endswith((".", "!", "?", '"', "”")):
            return None
        return text
