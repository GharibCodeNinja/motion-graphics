# Story structures

The problem, solution, benefits, call-to-action funnel is one structure out of many, and using it every time is the quickest way to make every video feel the same.
Before writing a script, pick the structure from the brief's goal and audience, say which and why, and let the beat table follow it. These are craft patterns for short-form video (15 to 60 s);
the niche files hold the evidence for what a given field actually does.

| structure | use it when | beat skeleton | components that fit |
|---|---|---|---|
| **Funnel** | the viewer must feel a pain and trust a fix (services, SaaS) | hook, 3 pains, solution, demo, benefits, CTA | hook_stack, flip_phrase, flow_demo, icon_benefit, cta_comment |
| **Before / after** | a visible change is the proof (renovation, design, automation) | the old state, the turn, the new state, what changed, CTA | compare_split, statement, stat_reveal |
| **Myth-buster** | the audience believes something wrong | the belief, "but", the truth, one proof, CTA | statement, question_word, stat_reveal |
| **Countdown / list** | tips, mistakes, reasons ("3 things...") | promise, item 1, item 2, item 3, payoff | list_reveal, statement, icon_benefit |
| **Tutorial** | the product is the story | the result first, step 1 to 4, the result again, CTA | typing_ui (a prompt typed, a click, steps ticking, a result), flow_demo, ui_card, statement |
| **Teaser / reveal** | a launch, an event, a product drop | a question or a hidden thing, clues, the reveal, the date | statement, question_word, stat_reveal |
| **Testimonial** | trust beats cleverness (local business, coaching) | the problem in the client's own words, the turn, the result, the quote, CTA | quote_card, stat_reveal, statement |
| **One-take journey** | the product is a workflow of 3 to 5 steps and the viewer should feel it as one continuous move | the hero falls in, each step reacts as it lands, the pull-out shows the whole course, CTA | hero_journey, then end_card |
| **Explainer** | a claim backed by numbers or by who it works with | the claim, the chart or the logos, the rotating "for every ..." line, CTA | chart_reveal, logo_cloud, rotating_word, kinetic_triplet, tilted_card |
| **Manifesto** | a brand or personal brand with a point of view | one belief, three lines that build, the brand, the line to remember | statement, silhouette_calm, end_card |
| **Comparison** | the buyer is choosing between options | the choice, option A's cost, option B's cost, the verdict, CTA | compare_split, list_reveal |
| **Story arc** | a founder or customer story | a person, a struggle, a turning point, the result, the invitation | quote_card, statement, silhouette_calm, ui_card |

## Choosing
1. The goal: a lead (funnel, tutorial, comparison), trust (testimonial, before/after), attention (myth-buster, teaser), identity (manifesto, story arc).
2. The audience's state: they do not know they have a problem (myth-buster, before/after); they know and are comparing (comparison, testimonial); they know the product (teaser, tutorial).
3. The previous videos for this client (`python scripts/mix.py check projects/<slug>` after the first build): do not reuse a structure back to back.
4. Say it in one line in the script's header: "Structure: myth-buster (the audience believes X)". If the client questions it, the reason is already written.

## Hooks differ by structure
Funnel: the pain as a question. Before/after: the "after" frame first. Myth-buster: the belief stated flatly. Countdown: the number. Teaser: the unanswered question. Testimonial: the quote's sharpest line. Manifesto: the belief. Comparison: the choice. Story arc: the person.
The first frame always shows something; never open on a logo.

## Code-drawn visuals when there are no pictures
With no photos to build the middle from, `signature_visual` (cubes for building blocks, particles for data or AI, a blob for flexibility) is the "how did they make that" moment: put it where a manifesto, a teaser or a product story needs a symbol, and caption it in four words or fewer.

## Pictures make the structure feel different
A structure built only from text and cards looks like a template in any style. When the client has photos, product shots or a founder portrait, build the middle of the video from them: `media_window` for scenes (the making, the place, the proof) and `cutout_parallax` for the hero reveal of the product or person. A teaser or reveal, a before/after and a story arc all gain most from a real picture at the turning point.

## Every video gets one beat that breaks the pattern
One beat in a different style (`"style"` on the beat), or one beat built by hand, at the moment that carries the idea: the reveal, the quote, the proof. It is what makes a video feel designed and not assembled.
