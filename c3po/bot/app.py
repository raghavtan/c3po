import json
from contextlib import asynccontextmanager
from datetime import datetime

import aioredis
from fastapi import FastAPI, Request
from slack_sdk.web.async_client import AsyncWebClient

from c3po.bot.models import get_model
from c3po.bot.retriever import retrieve, load_retriever
from config.constants import Config

model = get_model()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the retriever on startup
    load_retriever()
    yield


slack = AsyncWebClient(token=Config.SLACK_BOT_TOKEN)
app = FastAPI(lifespan=lifespan)
redis = aioredis.from_url(Config.REDIS_URL)


async def get_thread_history(thread_ts: str):
    if not thread_ts:
        return []
    raw = await redis.get(f"thread:{thread_ts}")
    if not raw:
        return []
    return json.loads(raw)


async def append_thread_history(thread_ts: str, entry: dict, limit=20):
    key = f"thread:{thread_ts}"
    raw = await redis.get(key)
    lst = json.loads(raw) if raw else []
    lst.append(entry)
    lst = lst[-limit:]
    await redis.set(key, json.dumps(lst), ex=60 * 60 * 24 * 30)


def build_prompt(query: str, retrieved: list, thread_history: list):
    header = (
        "You are an internal support assistant. Use ONLY the provided snippets. "
        "Answer concisely with steps and commands if applicable. Provide two suggested follow-up questions. "
        "Cite sources inline like [confluence:PAGE-1]."
    )
    snippet_texts = []
    for r in retrieved[:6]:
        src = r.get("source_name")
        doc = r.get("doc_id")
        snippet = r.get("text", "")[:800]
        snippet_texts.append(f"[{src}:{doc}]\n{snippet}\n")
    snippets = "\n\n".join(snippet_texts)
    history = "\n".join([f"{h.get('from')}: {h.get('text')}" for h in thread_history[-10:]])
    prompt = f"{header}\n\nCONTEXT SNIPPETS:\n{snippets}\n\nTHREAD HISTORY:\n{history}\n\nQUESTION: {query}\n\nANSWER:"
    return prompt


@app.post("/slack/events")
async def slack_events(request: Request):
    payload = await request.json()
    # handle url_verification etc. (omitted for brevity)
    ev = payload.get("event", {})
    if not ev:
        return {"ok": True}
    if ev.get("type") == "app_mention" or (
            ev.get("type") == "message" and not ev.get("bot_id") and ev.get("channel_type") == "channel"):
        text = ev.get("text", "")
        thread_ts = ev.get("thread_ts") or ev.get("ts")
        channel = ev.get("channel")
        user = ev.get("user")
        await append_thread_history(thread_ts, {"from": "user", "text": text, "user": user, "ts": ev.get("ts")})
        thread_history = await get_thread_history(thread_ts)
        retrieved = retrieve(text)
        # rerank if available
        try:
            retrieved = model.rerank(text, retrieved, top_n=6)
        except Exception:
            pass
        prompt = build_prompt(text, retrieved, thread_history)
        # send "thinking" ephemeral message
        thinking = await slack.chat_postMessage(channel=channel, thread_ts=thread_ts, text="_Thinking_...")
        try:
            answer = model.generate(prompt)
        except Exception as e:
            await slack.chat_postMessage(channel=channel, thread_ts=thread_ts,
                                         text=f"Error generating answer: {e}. Tagging team.")
            if Config.TEAM_CHANNEL:
                await slack.chat_postMessage(channel=Config.TEAM_CHANNEL,
                                             text=f":warning: Failed generation for question in <#{channel}>. Please check.")
            return {"ok": True}
        # prepare sources context block
        top_sources = [f"{r['source_name']}:{r['doc_id']} (score {r['score']:.3f})" for r in retrieved[:3]]
        blocks = [
            {"type": "section", "text": {"type": "mrkdwn", "text": answer}},
            {"type": "context", "elements": [{"type": "mrkdwn", "text": "*Sources used:* " + ", ".join(top_sources)}]},
            {"type": "actions", "elements": [
                {"type": "button", "text": {"type": "plain_text", "text": "Show sources"},
                 "value": json.dumps({"sources": retrieved[:3]}), "action_id": "show_sources"},
                {"type": "button", "text": {"type": "plain_text", "text": "Tag team"},
                 "value": json.dumps({"thread": thread_ts, "channel": channel}), "action_id": "tag_team"}
            ]}
        ]
        await slack.chat_update(channel=channel, ts=thinking["ts"], text=answer, blocks=blocks)
        await append_thread_history(thread_ts,
                                    {"from": "assistant", "text": answer, "ts": datetime.utcnow().isoformat()})
    return {"ok": True}


@app.post("/slack/actions")
async def slack_actions(request: Request):
    form = await request.form()
    payload = json.loads(form["payload"])
    action_id = payload["actions"][0]["action_id"]
    channel = payload["channel"]["id"]
    user = payload["user"]["id"]
    if action_id == "tag_team":
        val = json.loads(payload["actions"][0]["value"])
        thread = val["thread"]
        target_channel = Config.TEAM_CHANNEL
        if target_channel:
            await slack.chat_postMessage(channel=target_channel,
                                         text=f":rotating_light: <@{user}> requested help in <#{channel}> (thread {thread})",
                                         thread_ts=thread)
        else:
            await slack.chat_postMessage(channel=channel, thread_ts=thread, text="No team channel configured.")
        return {"ok": True}
    if action_id == "show_sources":
        val = json.loads(payload["actions"][0]["value"])
        sources = val.get("sources", [])
        text = "\n\n".join(
            [f"*{s['source_name']}:{s['doc_id']}* (score {s['score']:.3f})\n{s['text'][:800]}" for s in sources])
        await slack.chat_postMessage(channel=channel, thread_ts=payload["message"]["ts"], text=text)
        return {"ok": True}
    return {"ok": True}
