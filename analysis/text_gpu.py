"""The part of the text test that needs a GPU (under 30 GB). It sees text only: no outcome, no date, no confidence, no name.

  python text_gpu.py texts.jsonl    writes vectors.npy and yes.json, one row per line of the input, in the same order
"""
import gc, json, sys, time
import numpy as np, torch
from transformers import AutoModel, AutoModelForCausalLM, AutoTokenizer

torch.cuda.set_per_process_memory_fraction(28e9 / torch.cuda.get_device_properties(0).total_memory)  # the machine is shared
EMBED, EMBED_AT = "Qwen/Qwen3-Embedding-8B", "1d8ad4ca9b3dd8059ad90a75d4983776a23d44af"
ASK, ASK_AT = "unsloth/Qwen3-32B-bnb-4bit", "7f721e74a6a8cc9ee352f7e49303a2c1705f9083"
LIMIT = 2048
QUESTION = ("An AI agent reviewed an issue in the {project} issue tracker and proposes to close it. Its proposal is below. A member of the team will now decide. "
            "Will they close the issue for the reason the agent gives? Answer Yes or No.\n\n{text}")
rows = [json.loads(line) for line in open(sys.argv[1])]
start = time.time()


def batches(lengths, size):
    order = np.argsort(lengths)[::-1]
    for i in range(0, len(order), size):
        yield order[i:i + size]
        if i // size % 20 == 0: print(f"{i}/{len(order)} after {time.time() - start:.0f} s, {torch.cuda.max_memory_reserved() / 1e9:.1f} GB", flush=True)


@torch.inference_mode()
def vectors():
    tok = AutoTokenizer.from_pretrained(EMBED, revision=EMBED_AT, padding_side="left")
    model = AutoModel.from_pretrained(EMBED, revision=EMBED_AT, dtype=torch.float16, attn_implementation="sdpa").cuda().eval()
    length = [len(x) for x in tok([r["text"] for r in rows])["input_ids"]]
    out = np.zeros((len(rows), model.config.hidden_size), np.float32)
    for i in batches(length, 8):
        x = tok([rows[k]["text"] for k in i], padding=True, truncation=True, max_length=LIMIT, return_tensors="pt").to("cuda")
        last = model(**x).last_hidden_state[:, -1].float()  # left padding, so the last place is the last word
        out[i] = torch.nn.functional.normalize(last, dim=1).cpu().numpy()
    np.save("vectors.npy", out)
    return length


@torch.inference_mode()
def yes():
    tok = AutoTokenizer.from_pretrained(ASK, revision=ASK_AT, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(ASK, revision=ASK_AT, device_map={"": 0}).eval()
    said = {w: [i for i in {tok.encode(v, add_special_tokens=False)[0] for v in (w, " " + w, w.lower(), w.upper())}] for w in ("Yes", "No")}
    prompts = []
    for r in rows:
        text = tok.decode(tok(r["text"], truncation=True, max_length=LIMIT, add_special_tokens=False)["input_ids"])
        prompts.append(tok.apply_chat_template([dict(role="user", content=QUESTION.format(project=r["project"], text=text))], tokenize=False, add_generation_prompt=True, enable_thinking=False))
    out, mass = np.zeros(len(rows)), np.zeros(len(rows))
    for i in batches([len(p) for p in prompts], 4):
        x = tok([prompts[k] for k in i], padding=True, return_tensors="pt", add_special_tokens=False).to("cuda")
        p = model(**x, logits_to_keep=1).logits[:, -1].float().softmax(-1)
        a, b = p[:, said["Yes"]].sum(-1), p[:, said["No"]].sum(-1)
        out[i], mass[i] = (a / (a + b)).cpu().numpy(), (a + b).cpu().numpy()
    return out, mass


length = vectors()
gc.collect(); torch.cuda.empty_cache()
p, mass = yes()
json.dump(dict(yes=p.tolist(), least_mass_on_yes_or_no=float(mass.min()), mean_mass=float(mass.mean()), longer_than_limit=sum(n > LIMIT for n in length), median_tokens=float(np.median(length)),
               most_memory_gb=torch.cuda.max_memory_reserved() / 1e9, seconds=time.time() - start), open("yes.json", "w"))
print("done", flush=True)
