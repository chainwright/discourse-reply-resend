# What happens when a bot sends the same Discourse reply twice

A bot posts a reply, the connection drops, and nobody knows whether the post went through. Is it safe to send it again? These scripts ask a real Discourse.

## On your own forum

`own_forum.py` needs Python 3 and nothing else. It sends three pairs of identical replies: 5 seconds apart, 130 seconds apart, and both at the same moment. Then it counts what is really in the topic. On a quiet forum the last pair looks safe, because the first reply is saved before the second is looked at. A slow forum is a different story, see below.

```
export DISCOURSE_API_KEY=...
python3 own_forum.py --url https://forum.example.com --user your-bot --topic 1234        # shows the plan, posts nothing
python3 own_forum.py --url https://forum.example.com --user your-bot --topic 1234 --yes  # about 3 minutes
```

- Use the key and the username your bot really uses. Moderator accounts get different answers.
- A granular key with only `topics: write` works too. Discourse won't let it read the topic, so the script compares post ids instead of counting replies.
- Make a fresh topic that only your team can see. The script leaves 3 to 6 short replies in it. If the category holds posts for approval, they go to the review queue instead.
- The key goes only to the address you give, and a redirect stops the script. The results file has no key in it.

## In a throwaway forum

`run.py` tries 20 cases that you wouldn't want on a live forum: a client that gives up while Discourse is still saving, a category with approval, posting limits, a hidden marker in the text. You need Docker, about 8 GB of disk and 3 GB of memory.

```
docker run -d --name disc --memory 2600m -v "$PWD:/work" --entrypoint sleep discourse/discourse_test:release infinity
docker exec disc bash /work/up.sh
docker exec -d disc bash -c '. /work/env.sh; exec bundle exec pitchfork -c config/pitchfork.conf.rb'
docker exec disc python3 -u /work/run.py      # about 5 minutes, writes results.json
docker rm -f disc
```

`slow.rb` holds a reply for a few seconds before it is saved, the way a busy server would. It only goes into the throwaway forum.

## What I got

Discourse 2027.1.0-latest, default settings, 28 December 2026. Every bot except the moderator is a month-old account of its own, because posting limits are counted per account.

| Same reply sent again | Ordinary bot | Moderator bot |
| --- | --- | --- |
| after 5 s | original id | original id |
| after 130 s | 422 "too similar" | posted twice |
| after 310 s | posted twice | not tried |
| client gave up at 10 s, Discourse finished at 12 s, resent at 40 s | original id | original id |
| same, but resent right away | 422, one reply | posted twice |
| 2 s later, while the first is still being saved | 422, one reply | posted twice |

| Other cases | Result |
| --- | --- |
| same text in two topics, 8 s apart | ordinary bot 422, moderator posts both |
| same text in two topics, each with its own `<!-- marker -->` | both posted, readers don't see the marker |
| category with approval | 200, `"action": "enqueued"`, no id |
| two different replies 2 s apart | 429 |
| reply refused, reason fixed, same text sent after 5 s | the old refusal again; after 130 s it went through |

So one identical resend works if the first attempt has already finished and less than two minutes have passed. The API reference doesn't mention this, it comes from `create` in Discourse's `posts_controller.rb`. Check it again after upgrades.
