# Templates

The course's own working documents, so outputs come out in the shape Paddy's team uses. Fill them with real channel data (the `channel_stats`, `find_outliers` and `youtube_search` tools), and put `[ ]` where a fact is unknown. Never invent views or results.

## 1. Audience overview (L01 template, used with L01 34:31 to 40:36)

Keep each line to one or two words, and skip prompts that do not apply.

```
Audience overview: <channel>
Cluster
  Niche:
  Age range:
  Main countries:
  Similar channels:
TAM
  Estimate of TAM:
  Current avg views/video:        (channel_stats median)
  % of TAM you are at:
Personality
  Who?
  What are they like?
  What do they like?
  What do they not like?
  What do they come to you for?
  What vibe do they have?
```

## 2. Outlier breakdown (L02 idea development template, top half)

One per outlier, internal (2x+ your average, L02 30:58) or external (3x+ their average in the last 365 days, Y1 42:10). Read the first minute with `video_transcript` for the hook and structure fields; leave them `[ ]` if you could not.

```
Title:                         (views, age, outlier multiple, e.g. 300K, 3 months, 4.5x)
Content summary:
  ->
Structure summary:
  ->
What worked well?
  -> Hook:
  -> Packaging:
  -> Structure:
What didn't work well?
  ->
How can we improve / twist / adapt this video?
  -> Repeat:
  -> Staircase:
  -> Twist:
```

## 3. Idea one-pager (L02 idea development template, bottom half; L02 1:05:12)

Write one for each of the roughly 10 ideas that survive your criteria. A sketch lets someone judge the idea; a title in a spreadsheet does not (L02 1:07:34).

```
TN sketch:                     (rough drawing, stick figures are fine, or a described image)
Why? (justify the idea in 3 points)
  1.
  2.
  3.
Title(s):                      (primary + backup)
Logline:                       (one sentence a stranger can repeat)
Skeleton:                      (rough direction of the video)
```

## 4. AI idea brainstorm prompt (L02-page, posted by Raph; Paddy walks through it at L02 38:01)

Paste the channel's title and views history (from `channel_stats`) under it.

```
Find attached my full channel's history of titles and video performance. Help me brainstorm new video ideas.
Step 1: Identify outliers. Using the views provided, flag any video at 2x+ the channel's average views as an "outlier."
Step 2: Brainstorm from each outlier using three frames:
  Repeat: the same idea with very small/slight changes
  Staircase: levelling up the idea by increasing stakes, scale, or a key variable
  Twist: taking the idea and pointing it in a new direction
Generate at least 20 ideas total across all outliers and frames. Skip a frame if it doesn't produce a genuinely
distinct idea, but keep generating until you hit the 20-idea minimum.
Step 3: Output. For each idea: title only, under 60 characters; the frame used; the source outlier title in
parentheses. Group by source outlier. Drop or merge near-duplicates, even across frames.
```

Paddy's warning: use AI for options, not to do all the ideation (see `topics/ideas.md`).

## 5. Ideation sheet (XL3, Arnav's simplified version of the team's client sheet)

Three stages, one sheet. Revisit monthly.

```
Stage 1, topic ideation (the "100 ideas")
  | name (who pitched it) | working title | external data (views, age, outlier score) | why it worked (hypothesis) |
  Highlight: green = will pass the elimination criteria, yellow = maybe (revisit later)
Stage 2, development (green ideas only)
  | working title | TN sketch | notes |
Stage 3, hypothesis and experimental log (videos you are making)
  | video | link to title + thumbnail | hypothesis: how you expect it to do | what happened | learning |
```

The hypothesis column is the part Arnav calls most important: without it, an experiment that lands at 7 out of 10 looks like a failure (XL3 04:17).

## 6. Thumbnail brief (L03 15:49, GC4 23:17, XL4)

Simple is fine (photos, a sketch, stick figures, AI examples). The detailed version Paddy's team gives clients:

```
Video:                         Primary title:
Three-question answers         (L04 18:21)
  I clicked because I want to:
  Most interesting visual:
  Unanswered question:
Concept 1..5                   (each a different image, not a changed arrow or word, L03 18:54)
  Reference image(s):          (scrapbook of 8+ references, XL4)
  What is shown:
  Shooting directions:         (pose, expression, camera position, props)
  Text (under 5 words, or none):
  Variations:
Source photos to shoot:        about 50 per concept (GC4 24:40)
```

AI route (XL4): references, then a rough design in Canva, then specific prompts with the reference images attached, then tweaks. Treat AI output as a concept to shoot from, not a final thumbnail.

## 7. Retention skeleton (L06 01:20 to 47:29)

One page, before the script. A third party should understand where the video goes (L06 25:57).

```
Structure:                     (puzzle list / three-act / progression curve / challenge / compilation)
Intro:                         promise confirmed in the first 5-10 s, only necessary context, roadmap, bridge
Part 1:
  device: foreshadowing / "soon why, first X" (a minute or two in)
Bridge:
Part 2:
  device: revisit storyline (around 4-5 minutes)
  sponsor/CTA? hook the next storyline first
Bridge into the final act:
Part 3:
  device: reaffirm the mission before the last point
Payoff / ending:               end fast
```

## 8. Launch log (expected outcome, L04 48:25 to 52:10)

Written before you press publish. Scale: YouTube Studio's ranking against your last 10 uploads, 1 = best, 10 = worst.

```
Video:                         Upload date:
Expected rank (1-10): first hour __  first day __  first week __
Why: similar videos' data / how it feels vs your average / context (timing, momentum, experiment?)
Test: thumbnails A (preferred) / B / C, title:
At 24-48 h: actual rank __  vs expectation: above / at / under  -> action (testing.md scenarios)
Learning:
```

## 9. AI hook / intro writer project (GC6-project-files)

A project for Claude, ChatGPT or Gemini. Paddy said he would share it in the replay comments (GC6 21:56). The project file names no author. Paste its instructions as project instructions, then send one message per video.

Upload two sets of intros:
- **Your top performers**: your own intros that retained well. They set the voice, pace, sentence length and energy. Match them.
- **Reference intros**: other creators' intros you find structurally interesting. Take the mechanism, sequencing and tension devices, never the phrasing or personality.

Steps:
1. Diagnose the premise: the one promise, and what makes someone care in the first 5 seconds.
2. Critique the draft hook in 3-4 blunt bullets. No compliment sandwich.
3. Write 8 hooks.

Rules for the hooks:
- Each hook uses a different mechanism: cold open mid-action, contradiction of an assumption, stakes, personal cost, unanswered question, proof-of-concept demo, credential-then-subvert, negative framing.
- Written to be spoken. Short sentences, contractions. No "in this video", no "hey guys", no restating the title.
- 40-90 words each (about 15-35 seconds). The first sentence must earn the second. Promise only what the video can deliver. Note a B-roll need in one line.

Output per hook: name, the hook as spoken, why it works, what it derives from, risk. Close with "My pick": one hook and why, plus the one-line fix to the draft.

Per message: PREMISE, TITLE + THUMBNAIL, MY DRAFT HOOK, CONTEXT (length, cold-open footage, constraints).

The same file holds a second project, a skeleton writer. It turns a rough voice-note idea into a one-page beat skeleton (no scripts), picks one of five storytelling structures, and lists the promise, payoff, 5-8 beats, re-hooks, open loops, weakest point and an alternative structure. It learns beat rhythm from the creator's top transcripts and sequencing from reference transcripts.
