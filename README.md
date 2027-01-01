# ComfyUI Character Consistency

Trait-locked character prompt nodes for ComfyUI. Define a character **once** —
hair color and style, eye color, outfit, accessories, distinguishing
features — then compose prompts that keep those traits stable across
generations, instead of watching the model quietly turn your brown-haired
side-braid character into a blonde with loose hair by the third image.

![Without trait locking the character drifts every scene; with trait locking she stays the same](assets/comparison.gif)

*Same three scenes, two ways. Left: no locking — hair color, hairstyle,
eye color and the X ornament mutate from scene to scene. Right: one
profile — brown hair, side braid, X hair ornament, blue eyes, cream
turtleneck — trait-locked into every prompt. Demo images are
AI-generated illustrations of what trait-locked prompts aim for.*

## Why

Anime checkpoints drop or mutate defining traits unless prompts fight for
them. The usual fix — copy-pasting a long trait string into every prompt and
hand-writing "wrong hair color" negatives — is tedious and easy to get
inconsistent. These nodes do it structurally:

- **Weight locking**: identity traits are emitted with adjustable weights,
  e.g. `(brown hair:1.20), (side braid:1.20), (x hair ornament:1.20)`.
- **Mutation guards**: the negative prompt is derived from the profile.
  Brown hair in the profile automatically negatives every other hair color;
  a locked accessory adds `missing x hair ornament`; plus
  `inconsistent character, different character` guards.
- **One profile, many scenes**: the variation node turns a list of scenes
  into a batch of prompts that all describe the same character.

## Install

**ComfyUI-Manager**: search for "Character Consistency Prompts" and install.

**Manual**:

```sh
cd ComfyUI/custom_nodes
git clone https://github.com/SuCicada/comfyui-character-consistency
```

Restart ComfyUI. No extra dependencies, no models to download — pure prompt
logic, works with any checkpoint.

## Nodes

| Node | Inputs | Outputs | Purpose |
|---|---|---|---|
| **Character Profile** | name, hair color, hair style, eye color, outfit, accessories, features, art style | `profile`, `summary` | Define locked traits once |
| **Character Prompt Composer** | profile, mode, lock strength, scene, action, expression, camera (+ optional extras) | `positive`, `negative` | One scene, trait-locked prompts |
| **Character Variations (batch)** | profile, mode, lock strength, variations list | `positive_prompts` (one per line), `negative_prompt`, `count` | Consistent multi-scene prompt set |

Modes:

- `danbooru` — comma-separated tags for anime checkpoints
  (Illustrious / Pony / Animagine style).
- `natural` — sentence prompts for SDXL / Flux style models.

Lock strength: `1.0` disables weighting; `1.15–1.3` is a good range for
identity traits. Outfit is locked slightly weaker so scene-appropriate
clothing changes stay possible.

## Example

Profile:

| Field | Value |
|---|---|
| hair color | brown |
| hair style | long hair, side braid |
| eye color | brown |
| outfit | white dress, red ribbon |
| accessories | x hair ornament |
| art style | anime coloring |

Scene: `classroom`, action: `reading`, expression: `gentle smile`,
camera: `upper body`, lock strength `1.2`, mode `danbooru`.

**Without locking** (what you'd type by hand, and what drifts):

```text
anime coloring, brown hair, long hair, side braid, brown eyes,
x hair ornament, white dress, gentle smile, reading, classroom, upper body
```

**With the composer node**:

```text
positive:
anime coloring, (brown hair:1.20), (long hair:1.20), (side braid:1.20),
(brown eyes:1.20), (x hair ornament:1.20), (white dress:1.10),
(red ribbon:1.10), gentle smile, reading, classroom, upper body

negative:
lowres, bad anatomy, bad hands, ... , black hair, blonde hair, red hair,
pink hair, blue hair, ... , blue eyes, green eyes, ... ,
hair color change, inconsistent character, different character,
missing x hair ornament
```

![Workflow diagram](assets/workflow.png)

*Workflow diagram: Character Profile feeds the Prompt Composer; the composed
positive/negative prompts go to your CLIP Text Encode nodes.*

## Variations example

```text
classroom | reading | gentle smile | upper body
sunset beach | holding a cicada | looking at viewer
rooftop | wind blowing hair | from side
# lines starting with # are skipped
cafe | drinking tea
```

Each line becomes a full trait-locked prompt; the shared negative prompt is
emitted once. Feed `positive_prompts` into your favorite batch/queue node to
generate a consistent character set.

## Tips

- Keep the profile to traits that actually define the character. Locking
  everything at 1.4 makes prompts brittle; lock identity, let scenes breathe.
- If a trait still drops, raise lock strength by 0.05–0.1 before adding
  more tags.
- Accessories and features are your strongest identity anchors — a hair
  ornament or a mole does more for recognizability than hair color alone.

### Custom hair and eye colors

The profile strips whitespace and lowercases colors, but does not validate
or map them to aliases. Mutation guards in both modes exclude an exact match
from these fixed lists:

- Hair: `black`, `brown`, `blonde`, `red`, `pink`, `blue`, `green`,
  `purple`, `silver`, `white`, `orange`, `grey`.
- Eyes: `brown`, `blue`, `green`, `red`, `purple`, `yellow`, `pink`,
  `grey`, `black`, `orange`.

A listed color therefore guards against the other listed colors, not itself.
An unlisted color such as `auburn` is still emitted as a positive trait,
but every listed hair color becomes a negative guard. A multi-word color
like `light brown` can conflict with its base color: in Danbooru mode
(default lock strength 1.2), the positive includes `(light brown hair:1.20)`
while the negative includes `brown hair`. The same issue applies to eye
colors, e.g. `light blue` and `blue eyes`.

Use the nearest listed color for the profile and put the nuance in `features`
(for example, `hair_color="brown"`, `features="light brown hair"`). The
positive now includes `(brown hair:1.20), (light brown hair:1.20)` and
`brown hair` is no longer a negative guard. If you keep the custom color,
review the composed negative prompt and edit it before encoding if necessary.
`extra_negative` only adds tags; it cannot remove an automatically generated
guard. These are prompt-text behaviors, not a guarantee of generated identity
or color.

## 中文说明

ComfyUI 角色一致性提示词节点。把角色特征（发色、发型、瞳色、服装、配饰、
标志性特征）定义一次，之后每个场景的提示词都自动带权重锁定这些特征，
负面提示词也会自动生成"错误发色/瞳色、配饰缺失、角色不一致"等防变异词，
避免生成几张之后角色就"换了个人"。支持 Danbooru 标签模式和自然语言模式，
无额外依赖、无需下载模型。

## License

MIT © SuCicada
